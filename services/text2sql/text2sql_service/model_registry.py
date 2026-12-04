from importlib import import_module

MODEL_PACKAGES = (
    "text2sql_service.modules.database_connection.models",
    "text2sql_service.modules.data_dictionary.models",
    "text2sql_service.modules.business_model.models",
    "text2sql_service.modules.metric_management.models",
    "text2sql_service.modules.glossary_management.models",
    "text2sql_service.modules.expert_rule_management.models",
    "text2sql_service.modules.text2sql.models",
)


def register_all_models() -> None:
    for package in MODEL_PACKAGES:
        import_module(package)
