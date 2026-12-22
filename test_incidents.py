import unittest
from fastapi.testclient import TestClient
from server.app import app
from server.incidents import CASES, IncidentAction, IncidentEnvironment
from pydantic import ValidationError


class IncidentTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(CASES), 12)
        for key, c in CASES.items():
            self.assertEqual(len(c['meters']), 6)
            self.assertEqual(len(c['rounds']), 3)
            for seed in [0, 15, 23]:
                env = IncidentEnvironment()
                obs = env.reset(case_id=key, seed=seed)
                for i, r in enumerate(c["rounds"]):
                    self.assertNotIn('answer', obs.model_dump())
                    self.assertEqual(len(obs.evidence), i)
                    self.assertEqual(len(set(obs.options)), len(obs.options))
                    want = [obs.options.index(r["options"][j]) for j in r["answer"]]
                    obs = env.step(IncidentAction(choices=want[::-1]))
                    self.assertEqual(obs.reward, 1)
                    self.assertEqual(obs.done, i == 2)
                self.assertEqual(env.state.score, 3)
                with self.assertRaises(ValueError):
                    env.step(IncidentAction(choices=[0]))

    def test_wrong_answer_and_reset(self):
        e = IncidentEnvironment()
        e.reset(case_id="festival")
        for choices in ([0, 0],):
            with self.assertRaises(ValueError):
                e.step(IncidentAction(choices=choices))
        self.assertEqual(e.state.step_count, 0)
        self.assertEqual(e.step(IncidentAction(choices=[2,3])).reward, 0)
        self.assertEqual(e.state.step_count, 1)
        e.reset(case_id="ferry")
        self.assertEqual(e.state.step_count, 0)
        with self.assertRaises(ValueError):
            e.reset(case_id="unknown")
        for bad in [[], [True], [0,1,2], [4]]:
            with self.assertRaises(ValidationError):
                IncidentAction(choices=bad)

    def test_api(self):
        with TestClient(app) as client:
            for path in ("/", "/vlan.html", "/incidents/health", "/incidents/schema"):
                self.assertEqual(client.get(path).status_code, 200)
            with client.websocket_connect("/incidents/ws") as ws:
                ws.send_json({"type":"reset","data":{"case_id":"ferry","seed":0}})
                self.assertEqual(ws.receive_json()["data"]["observation"]["case_id"],"ferry")
                ws.send_json({"type":"step","data":{"choices":[0,2]}})
                self.assertEqual(ws.receive_json()["data"]["reward"],1)
            response = client.post("/incidents/step", json={
                "case_id":"ferry","seed":0,"history":[[0,2]],"action":{"choices":[0]}})
            self.assertEqual(response.json()["observation"]["score"],2)
