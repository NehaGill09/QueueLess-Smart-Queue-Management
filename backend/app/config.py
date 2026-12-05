from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    database_url: str = "sqlite:///./queueless.db"
    default_branch_id: str = "branch-downtown"
    frontend_base_url: str = "http://localhost:3000"
    admin_email: str = "admin@queueless.local"
    admin_password: str = "ChangeThisLocalPassword!"
    admin_password_salt: str = "replace-this-salt"
    jwt_secret: str = "local-development-secret-change-before-deploying"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
settings = Settings()
