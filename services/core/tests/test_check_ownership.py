import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_ownership", Path(__file__).parents[1] / "scripts" / "check_ownership.py"
)
own = importlib.util.module_from_spec(spec)
spec.loader.exec_module(own)


def test_counts_fk_sql_and_import_across_services(tmp_path):
    mod = tmp_path / "modules"
    (mod / "copilot" / "models").mkdir(parents=True)
    (mod / "energy").mkdir()
    (mod / "copilot" / "models" / "m.py").write_text('x = ForeignKey("tb_home.id")\n')
    (mod / "copilot" / "s.py").write_text(
        'q = "select 1 from tb_bill"\nfrom app.modules.energy.api import f\n'
    )
    (mod / "energy" / "ok.py").write_text(
        'q = "from tb_home"\nfrom app.modules.billing.api import b\n'
    )
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "user_preference.py").write_text(
        'x = ForeignKey("public.tb_users.id")\n'
    )
    found = own.measure(tmp_path)
    # file override: this model is notification's, so the users FK is a crossing
    assert "models/user_preference.py -> tb_users" in found["fk"]
    assert "modules/copilot/models/m.py -> tb_home" in found["fk"]
    assert found["sql"] == ["modules/copilot/s.py -> tb_bill"]
    assert found["import"] == ["modules/copilot/s.py -> energy"]


def test_a_service_tree_outside_core_belongs_to_its_service(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "m.py").write_text('x = ForeignKey("public.tb_home.id")\n')
    (tmp_path / "s.py").write_text('q = "select 1 from tb_users"\n')
    found = own.measure(tmp_path, "account")
    assert found["fk"] == ["models/m.py -> tb_home"]
    assert found["sql"] == []


def test_the_outbound_log_model_of_core_is_energys(tmp_path):
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "privacy.py").write_text('x = ForeignKey("public.tb_home.id")\n')
    assert own.measure(tmp_path)["fk"] == []


def test_per_service_infrastructure_tables_have_no_owner(tmp_path):
    (tmp_path / "s.py").write_text('q = "tb_idempotency tb_outbox tb_processed_message"\n')
    assert own.measure(tmp_path, "copilot")["sql"] == []
