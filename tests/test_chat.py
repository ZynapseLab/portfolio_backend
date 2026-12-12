import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic_settings import DotEnvSettingsSource

os.environ.update(
    JWT_SECRET="test" * 8, OPENROUTER_API_KEY="test",
    SQLITE_DB_PATH=":memory:", LANGSMITH_TRACING="false",
)
with patch.object(DotEnvSettingsSource, "_read_env_files", return_value={}):
    from app.config import settings

from app.agent import llm
from app.agent.nodes import classifier, contact_handler, generator, retriever
from app.db import connection
from app.services import email_service, knowledge_service as knowledge

with patch.dict("sys.modules", {"app.services.langsmith_tracer": MagicMock()}):
    from app.routes import chat


class MemoryTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        connection.init_db()
        self.addCleanup(connection.close_db)
        self.db = connection.get_connection()


class RetrievalTests(MemoryTest):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(knowledge, "_knowledge_cache", None))
        for scope in ("jonathan", "pablo", "project"):
            x = 0.1 if scope == "pablo" else 1
            for i, vector in enumerate(([x, 0, 0], [x, .001, 0], [x, 2, 0], [x, 0, 3], [-1, 0, 0])):
                self.db.execute(
                    "INSERT INTO knowledge_base(source_id,scope,sections,embedding) VALUES(?,?,?,?)",
                    (f"{scope}/{i}", scope, '["text"]', json.dumps(vector)),
                )

    async def test_balanced_after_deduplication(self):
        with patch.object(settings, "RETRIEVAL_GLOBAL_K_PER_PROFILE", 2), \
                patch.object(settings, "RETRIEVAL_PROJECT_K", 2):
            docs = await knowledge.vector_search([1, 0, 0], "global")
        self.assertCountEqual(
            [d["source_id"] for d in docs],
            [f"{scope}/{i}" for scope in ("jonathan", "pablo", "project") for i in (0, 2)],
        )
        context = knowledge.format_context(docs)
        for label in ("Perfil: Jonathan", "Perfil: Pablo", "Proyecto", "scope: project"):
            self.assertIn(label, context)

    async def test_personal_scope_and_threshold(self):
        self.db.execute("""INSERT INTO knowledge_base(source_id,scope,sections,embedding)
            VALUES('project/team_overview/team','project','["both"]','[1,0,0]')""")
        for scope in ("jonathan", "pablo"):
            docs = await knowledge.vector_search([1, 0, 0], scope)
            self.assertEqual({d["scope"] for d in docs}, {scope, "project"})
            self.assertNotIn("both", knowledge.format_context(docs))
            self.assertEqual(docs[-1]["score"], -1)
            with patch.object(settings, "RETRIEVAL_MIN_SCORE", .9):
                docs = await knowledge.vector_search([1, 0, 0], scope)
            self.assertCountEqual([d["source_id"] for d in docs], [f"{scope}/0", "project/0"])

    async def test_project_only_when_more_relevant_than_profiles(self):
        for query, expected in (([1, 0, 0], True), ([0, 1, 0], False)):
            self.db.execute("DELETE FROM knowledge_base WHERE scope='project'")
            self.db.execute("""INSERT INTO knowledge_base(source_id,scope,sections,embedding)
                VALUES('project/summary/a','project','["p"]',?)""",
                (json.dumps([0.6, 0.8, 0] if not expected else [1, 0, 0]),))
            self.enterContext(patch.object(knowledge, "_knowledge_cache", None))
            docs = await knowledge.vector_search(query, "jonathan")
            self.assertEqual(any(d["scope"] == "project" for d in docs), expected)

    async def test_force_project_from_classifier(self):
        self.db.execute("DELETE FROM knowledge_base WHERE scope='project'")
        self.db.execute("""INSERT INTO knowledge_base(source_id,scope,sections,embedding)
            VALUES('project/summary/a','project','["p"]','[0.6,0.8,0]')""")
        self.enterContext(patch.object(knowledge, "_knowledge_cache", None))
        docs = await knowledge.vector_search([0, 1, 0], "jonathan", force_project=True)
        self.assertTrue(any(d["scope"] == "project" for d in docs))

    async def test_configurable_deduplication(self):
        with patch.object(settings, "RETRIEVAL_DEDUPE_THRESHOLD", 1.0):
            docs = await knowledge.vector_search([1, 0, 0], "jonathan", top_k=2)
        self.assertEqual(
            [d["source_id"] for d in docs if d["scope"] == "jonathan"],
            ["jonathan/0", "jonathan/1"],
        )

    async def test_history_and_trace(self):
        history = [{"role": role, "content": text} for role, text in
                   [("user", "first"), ("user", "previous"), ("assistant", "reply")]]
        state = dict(user_message="follow up", conversation_history=history, scope="global")
        with patch.object(retriever, "generate_embedding", return_value=[1, 0, 0]) as embed:
            result = await retriever.retrieve(state)
            embed.assert_awaited_once_with("previous\nfollow up")
            trace = result["retrieval_trace"]
            self.assertTrue(trace[0]["with_history"])
            self.assertEqual(trace[0]["rank"], 1)
            self.assertNotIn("previous", str(trace))
            with patch.object(settings, "RETRIEVAL_HISTORY_MAX_WORDS", 1):
                await retriever.retrieve(state)
            self.assertEqual(embed.await_args.args, ("follow up",))


class NodeTests(MemoryTest):
    async def classify(self, raw):
        with patch.object(classifier, "get_prompt", return_value="prompt"), \
             patch.object(classifier, "classify_message", return_value=raw):
            return await classifier.classify({"user_message": "private", "scope": "global"})

    async def test_json_and_fenced_json(self):
        raw = '{"classification":"IN_DOMAIN","language":"es","resolved_scope":"pablo","about_project":true}'
        for response in (raw, f"```json\n{raw}\n```"):
            result = await self.classify(response)
            self.assertTrue(result["classifier_parse_ok"])
            self.assertEqual(result["classification"], "IN_DOMAIN")
            self.assertEqual(result["scope"], "pablo")
            self.assertEqual(result["detected_language"], "es")
            self.assertIs(result["about_project"], True)

    async def test_invalid_json(self):
        for raw in ("private", "[]", "{}", '{"classification": "private"}'):
            with self.assertLogs(classifier.logger, "WARNING") as logs:
                result = await self.classify(raw)
            self.assertEqual(result["classification"], "OUT_OF_DOMAIN")
            self.assertFalse(result["classifier_parse_ok"])
            self.assertNotIn("private", str(logs.output) + str(result))

    async def test_generation_language_and_temperature(self):
        async def chunks():
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="OK"))])

        client = MagicMock()
        create = client.chat.completions.create = AsyncMock(return_value=chunks())
        with (
            patch.object(generator, "get_stream_writer"),
            patch.object(generator, "get_prompt", return_value="prompt"),
            patch.object(llm, "get_openrouter_client", return_value=client),
            patch.object(settings, "GENERATION_TEMPERATURE", .15),
        ):
            await generator.generate(dict(detected_language="en", classification="CONTACT_INCOMPLETE"))
        self.assertEqual(create.await_args.kwargs["temperature"], .15)
        self.assertIn("detected language (en)", create.await_args.kwargs["messages"][0]["content"])

    async def test_english_contact(self):
        events = []
        data = dict(name="Test", email="test@example.org", country="", subject="Hi", message="Hello")
        with (
            patch.object(contact_handler, "check_email_rate_limit", return_value=(True, 0)),
            patch.object(contact_handler, "get_prompt", return_value="Thank you!"),
            patch.object(contact_handler, "get_stream_writer", return_value=events.append),
            patch.object(email_service.asyncio, "to_thread", side_effect=lambda fn: fn()),
            patch.object(email_service.aiosmtplib, "send", new_callable=AsyncMock) as smtp,
        ):
            result = await contact_handler.handle_contact(dict(contact_data=data, detected_language="en"))
        smtp.assert_awaited()
        self.assertEqual(result["contact_result"], "email_sent")
        self.assertEqual(events, [{"type": "token", "data": "Thank you!"}, {"type": "done"}])


class ChatTests(unittest.IsolatedAsyncioTestCase):
    async def test_stream_and_log(self):
        app = FastAPI()
        app.include_router(chat.router)
        events = [{"type": "token", "data": word} for word in ("private-", "answer")]
        events.append({"type": "done"})
        docs = [dict(rank=1, source_id="project/1", scope="project", score=.8, selection="project")]

        async def stream(state, **kwargs):
            yield "updates", {"classify": dict(
                classification="IN_DOMAIN", scope="global", scope_in="global",
                detected_language="en", classifier_parse_ok=True, user_message=state["user_message"],
            )}
            yield "updates", {"retrieve": {"retrieval_trace": docs}}
            for event in events:
                yield "custom", event
            yield "updates", {"generate": {"full_response": "private-answer"}}

        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "app.log"
        with (
            patch.object(settings, "LOG_FILE_PATH", str(path)),
            patch.object(chat, "compiled_graph", SimpleNamespace(astream=stream)),
            patch.object(chat, "get_trace_config", return_value={}),
            patch.object(chat, "check_chat_rate_limit", return_value=(True, 0)),
            patch.object(chat, "get_or_create_conversation", return_value={"id": 1}),
            patch.object(chat, "increment_messages_used", return_value=1),
            patch.object(chat, "append_message"),
            patch.object(chat, "get_active_messages", return_value=[]),
        ):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as client:
                response = await client.post("/chat", json={"message": "private-question"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/x-ndjson")
        self.assertEqual(response.headers["X-Messages-Used"], "1")
        self.assertEqual(response.headers["X-Messages-Limit"], str(settings.CHAT_DAILY_LIMIT))
        self.assertIn("X-Reset-At", response.headers)
        self.assertIn("session", response.cookies)
        self.assertEqual([json.loads(line) for line in response.iter_lines()], events)
        log = path.read_text()
        self.assertNotIn("private", log)
        entry = json.loads(log)
        self.assertEqual(entry["classification"], "IN_DOMAIN")
        self.assertEqual(entry["trace"]["retrieval"], docs)
        self.assertEqual(entry["trace"]["nodes"], ["classify", "retrieve", "generate"])
