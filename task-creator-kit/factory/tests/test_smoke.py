import json,tempfile
from task_factory.cli import Factory
def test_schema_and_batch():
 with tempfile.TemporaryDirectory() as d:
  f=Factory(d);f.add_adapter("mock",["true"],10);bid=f.create_batch("systems",2,"mock");status=f.status(bid)
  assert status["batch"]["state"]=="ready"
  assert len(status["jobs"])==24
  assert status["jobs"][0]["role"]=="designer"
