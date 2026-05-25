"""基金API路由单元测试"""
import sys
from unittest.mock import AsyncMock, MagicMock

# 模块级预mock：必须在任何app导入之前执行，避免触发MongoDB连接等重量依赖
_MODULE_MOCKS = {
    "tradingagents.config.config_manager": MagicMock(),
    "tradingagents.config": MagicMock(),
    "tradingagents.utils.logging_manager": MagicMock(),
    "tradingagents.utils.logging_init": MagicMock(),
    "tradingagents.graph": MagicMock(),
    "tradingagents.graph.trading_graph": MagicMock(),
    "tradingagents.agents": MagicMock(),
    "tradingagents.dataflows": MagicMock(),
    "tradingagents.dataflows.providers": MagicMock(),
    "tradingagents.dataflows.providers.china": MagicMock(),
    "tradingagents.dataflows.providers.china.fund_akshare": MagicMock(),
    "tradingagents.dataflows.providers.china.fund_tiantian": MagicMock(),
    "tradingagents.dataflows.providers.china.fund_cache": MagicMock(),
    "app.services.analysis_service": MagicMock(),
    "tradingagents.dataflows.interface": MagicMock(),
    "langgraph": MagicMock(),
    "langgraph.prebuilt": MagicMock(),
    "langgraph.graph": MagicMock(),
    "app.routers.analysis": MagicMock(),
    "app.routers.screening": MagicMock(),
    "app.routers.queue": MagicMock(),
    "app.routers.sse": MagicMock(),
    "app.routers.health": MagicMock(),
    "app.routers.favorites": MagicMock(),
    "app.routers.config": MagicMock(),
    "app.routers.reports": MagicMock(),
    "app.routers.database": MagicMock(),
    "app.routers.operation_logs": MagicMock(),
    "app.routers.tags": MagicMock(),
    "app.routers.tushare_init": MagicMock(),
    "app.routers.akshare_init": MagicMock(),
    "app.routers.baostock_init": MagicMock(),
    "app.routers.historical_data": MagicMock(),
    "app.routers.multi_period_sync": MagicMock(),
    "app.routers.financial_data": MagicMock(),
    "app.routers.news_data": MagicMock(),
    "app.routers.social_media": MagicMock(),
    "app.routers.internal_messages": MagicMock(),
    "app.routers.usage_statistics": MagicMock(),
    "app.routers.model_capabilities": MagicMock(),
    "app.routers.cache": MagicMock(),
    "app.routers.logs": MagicMock(),
    "app.services.auth_service": MagicMock(),
    "app.services.user_service": MagicMock(),
    "app.services.config_service": MagicMock(),
    "langchain_openai": MagicMock(),
    "langchain_core": MagicMock(),
    "langchain_anthropic": MagicMock(),
    "langchain_google_genai": MagicMock(),
    "chromadb": MagicMock(),
    "akshare": MagicMock(),
    "tushare": MagicMock(),
    "baostock": MagicMock(),
    "yfinance": MagicMock(),
    "praw": MagicMock(),
    "finnhub": MagicMock(),
    "stockstats": MagicMock(),
    "eodhd": MagicMock(),
    "app.services.portfolio_service": MagicMock(),
    "app.services.fund_service": MagicMock(),
    "app.services.rule_engine": MagicMock(),
}
for _mod_name, _mock in _MODULE_MOCKS.items():
    sys.modules[_mod_name] = _mock

# 配置 PortfolioService mock，使 check_rules 端点内部创建的实例方法可 await
_ps_mock = _MODULE_MOCKS["app.services.portfolio_service"]
_ps_mock.PortfolioService.return_value.list_items = AsyncMock(return_value=[])
_ps_mock.PortfolioService.return_value.get_penetration = AsyncMock(
    return_value={"total_value": 0, "underlying_stocks": [], "fund_overlap": []}
)
_ps_mock.PortfolioService.return_value.get_advice = AsyncMock(
    return_value={"items": [], "overall_risk": "low", "summary": ""}
)

import pytest
from bson import ObjectId


class TestFundRoutes:
    """基金API路由测试"""

    @pytest.fixture
    def mock_fund_service(self):
        return AsyncMock()

    @pytest.fixture
    def client(self, mock_fund_service):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"user_id": "test_user", "username": "test"}

        async def override_get_fund_service():
            return mock_fund_service

        from app.routers.funds import router as fund_router, get_current_user, get_db, get_fund_service
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_fund_service] = override_get_fund_service
        app.include_router(fund_router)

        return TestClient(app)

    def test_get_categories(self, client, mock_fund_service):
        mock_fund_service.get_categories = AsyncMock(return_value=["股票型", "混合型"])
        response = client.get("/api/funds/categories")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_screening_defaults(self, client, mock_fund_service):
        mock_fund_service.screen_funds = AsyncMock(return_value={"funds": [], "total": 0})
        response = client.get("/api/funds/screening?page=1&page_size=20")
        assert response.status_code == 200

    def test_screening_empty_types(self, client, mock_fund_service):
        mock_fund_service.screen_funds = AsyncMock(return_value={"funds": [], "total": 0})
        response = client.get("/api/funds/screening?fund_types=")
        assert response.status_code == 200

    def test_get_fund_info(self, client, mock_fund_service):
        mock_fund_service.get_fund_summary = AsyncMock(return_value={
            "info": {"code": "000001", "name": "华夏成长混合", "type": "混合型"},
            "rating": {}, "ranking": {}
        })
        response = client.get("/api/funds/000001")
        assert response.status_code == 200

    def test_get_fund_info_not_found(self, client, mock_fund_service):
        mock_fund_service.get_fund_summary = AsyncMock(return_value=None)
        response = client.get("/api/funds/999999")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] is None

    def test_get_fund_nav(self, client, mock_fund_service):
        mock_fund_service.get_fund_nav = AsyncMock(return_value=[])
        response = client.get("/api/funds/000001/nav")
        assert response.status_code == 200

    def test_get_fund_holdings(self, client, mock_fund_service):
        mock_fund_service.get_fund_holdings = AsyncMock(return_value=[])
        response = client.get("/api/funds/000001/holdings?year=2025")
        assert response.status_code == 200

    def test_get_fund_manager(self, client, mock_fund_service):
        mock_fund_service.get_fund_manager = AsyncMock(return_value={"name": "张三"})
        response = client.get("/api/funds/000001/manager")
        assert response.status_code == 200


class TestPortfolioRoutes:
    """持仓API路由测试"""

    @pytest.fixture
    def mock_portfolio_service(self):
        return AsyncMock()

    @pytest.fixture
    def client(self, mock_portfolio_service):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"id": "test_user", "user_id": "test_user", "username": "test"}

        async def override_get_portfolio_service():
            return mock_portfolio_service

        from app.routers.portfolio import router as portfolio_router, get_current_user, get_db, get_portfolio_service
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_portfolio_service] = override_get_portfolio_service
        app.include_router(portfolio_router)

        return TestClient(app)

    def test_list_portfolio(self, client, mock_portfolio_service):
        mock_portfolio_service.list_items = AsyncMock(return_value=[])
        response = client.get("/api/portfolio")
        assert response.status_code == 200

    def test_add_portfolio_item(self, client, mock_portfolio_service):
        mock_portfolio_service.add_item = AsyncMock(return_value={
            "_id": str(ObjectId()), "fund_code": "000001", "amount": 10000
        })
        response = client.post("/api/portfolio", json={
            "fund_code": "000001", "fund_name": "华夏成长", "amount": 10000
        })
        assert response.status_code == 200

    def test_update_not_found(self, client, mock_portfolio_service):
        mock_portfolio_service.update_item = AsyncMock(return_value=False)
        response = client.put("/api/portfolio/fake_id", json={"amount": 20000})
        data = response.json()
        assert data["success"] is False

    def test_delete_portfolio_item(self, client, mock_portfolio_service):
        mock_portfolio_service.delete_item = AsyncMock(return_value=True)
        response = client.delete("/api/portfolio/fake_id")
        assert response.status_code == 200

    def test_penetration(self, client, mock_portfolio_service):
        mock_portfolio_service.get_penetration = AsyncMock(return_value={
            "total_value": 0, "underlying_stocks": [], "fund_overlap": []
        })
        response = client.get("/api/portfolio/penetration")
        assert response.status_code == 200

    def test_advice(self, client, mock_portfolio_service):
        mock_portfolio_service.get_advice = AsyncMock(return_value={
            "items": [], "overall_risk": "normal", "summary": "当前持仓结构合理"
        })
        response = client.get("/api/portfolio/advice")
        assert response.status_code == 200


class TestRulesRoutes:
    """规则API路由测试"""

    @pytest.fixture
    def mock_rule_engine(self):
        return AsyncMock()

    @pytest.fixture
    def client(self, mock_rule_engine):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        app = FastAPI()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"id": "test_user", "user_id": "test_user", "username": "test"}

        async def override_get_rule_engine():
            return mock_rule_engine

        from app.routers.rules import router as rules_router, get_current_user, get_db, get_rule_engine
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        app.dependency_overrides[get_rule_engine] = override_get_rule_engine
        app.include_router(rules_router)

        return TestClient(app)

    def test_list_rules(self, client, mock_rule_engine):
        mock_rule_engine.list_rules = AsyncMock(return_value=[])
        response = client.get("/api/rules")
        assert response.status_code == 200

    def test_create_rule(self, client, mock_rule_engine):
        mock_rule_engine.create_rule = AsyncMock(return_value={
            "_id": str(ObjectId()), "name": "测试规则", "rule_type": "risk", "action": "减仓"
        })
        response = client.post("/api/rules", json={
            "name": "测试规则", "rule_type": "risk", "action": "减仓"
        })
        assert response.status_code == 200

    def test_update_rule(self, client, mock_rule_engine):
        mock_rule_engine.update_rule = AsyncMock(return_value=True)
        response = client.put("/api/rules/fake_id", json={"name": "更新规则"})
        assert response.status_code == 200

    def test_delete_rule(self, client, mock_rule_engine):
        mock_rule_engine.delete_rule = AsyncMock(return_value=True)
        response = client.delete("/api/rules/fake_id")
        assert response.status_code == 200

    def test_toggle_rule(self, client, mock_rule_engine):
        mock_rule_engine.toggle_rule = AsyncMock(return_value=False)
        response = client.put("/api/rules/fake_id/toggle")
        assert response.status_code == 200

    def test_check_rules(self, client, mock_rule_engine):
        mock_rule_engine.check_all = AsyncMock(return_value=[])
        response = client.post("/api/rules/check")
        assert response.status_code == 200

    def test_get_templates(self, client, mock_rule_engine):
        mock_rule_engine.get_templates = AsyncMock(return_value=[
            {"name": "单股集中度风控", "rule_type": "risk", "action": "减仓"}
        ])
        response = client.get("/api/rules/templates")
        assert response.status_code == 200
