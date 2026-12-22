import unittest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from server.app import app
from evaluate import reference
from server.environment import NetConfigEnvironment
from models import NetConfigAction


class TestLab(unittest.TestCase):
    def test_all_decisions_and_variants(self):
        seen = set()
        for seed in range(200):
            env = NetConfigEnvironment()
            other = NetConfigEnvironment()
            a = env.reset(seed=seed)
            b = other.reset(seed=seed, variant=1)
            for i in range(3):
                self.assertEqual(a.ports, b.ports)
                self.assertNotEqual(a.request, b.request)
                plan = reference(a)
                self.assertEqual(reference(b), plan)
                seen.add(plan)
                before = a.ports
                a = env.step(NetConfigAction(plan=plan))
                b = other.step(NetConfigAction(plan=plan))
                self.assertEqual(a.reward, 1)
                self.assertTrue(a.feedback["state_correct"])
                for port in before.keys() - {a.desk, a.uplink}:
                    self.assertEqual(before[port], a.ports[port])
                self.assertTrue(set(before[a.uplink]["allowed"]) <= set(a.ports[a.uplink]["allowed"]))
                self.assertEqual(a.done, i == 2)
            self.assertEqual(env.state.score, 3)
            with self.assertRaises(ValueError):
                env.step(NetConfigAction(plan=0))
        self.assertEqual(seen, set(range(9)))

    def test_veto(self):
        for plan in range(1, 8):
            env = NetConfigEnvironment()
            start = env.reset(seed=42)
            result = env.step(NetConfigAction(plan=plan))
            self.assertTrue(result.feedback["blocked"])
            self.assertEqual(result.ports, start.ports)
            self.assertEqual(result.reward, 0)
            partial = env.step(NetConfigAction(plan=1))
            self.assertEqual(partial.ports[start.desk]["data"], 283)
            self.assertFalse(partial.feedback["state_correct"])

    def test_invalid(self):
        for plan in [-1, 9, True, "2", 1.0]:
            with self.assertRaises(ValidationError):
                NetConfigAction(plan=plan)

    def test_web(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/health").status_code, 200)
            self.assertEqual(c.get("/schema").status_code, 200)
            self.assertEqual(c.post("/play", json={"seed":42, "plans":[8,7]}).json()["score"], 2)
            for data in ({"seed":42,"plans":[1]*4}, {"seed":42,"plans":[9]}, {"seed":-2}):
                self.assertEqual(c.post("/play", json=data).status_code, 422)
            with c.websocket_connect("/ws") as a, c.websocket_connect("/ws") as b:
                for ws in (a,b):
                    ws.send_json({"type":"reset","data":{"seed":42}})
                    self.assertFalse(ws.receive_json()["data"]["done"])
                a.send_json({"type":"step","data":{"plan":8}})
                self.assertEqual(a.receive_json()["data"]["reward"], 1)
                b.send_json({"type":"state"})
                self.assertEqual(b.receive_json()["data"]["step_count"], 0)


if __name__ == "__main__":
    unittest.main()
