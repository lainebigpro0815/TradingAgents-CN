"""基金API路由单元测试"""
import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from fastapi.testclient import TestClient


class TestFundRoutes:
    """基金API路由测试"""

    @pytest.fixture
    def mock_fund_service(self):
        return AsyncMock()

    @pytest.fixture
    def client(self, mock_fund_service):
        from app.main import app
        app.dependency_overrides.clear()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"user_id": "test_user", "username": "test"}

        async def override_get_fund_service():
            return mock_fund_service

        from app.routers.funds import get_current_user, get_db
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

        return TestClient(app)

    def test_get_categories(self, client, mock_fund_service):
        mock_fund_service.get_categories = AsyncMock(return_value=["股票型", "混合型"])
        response = client.get("/api/funds/categories")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_screening_defaults(self, client, mock_fund_service):
        mock_fund_service.screen_funds = AsyncMock(return_value=[])
        response = client.get("/api/funds/screening?page=1&page_size=20")
        assert response.status_code == 200

    def test_screening_empty_types(self, client, mock_fund_service):
        mock_fund_service.screen_funds = AsyncMock(return_value=[])
        response = client.get("/api/funds/screening?fund_types=")
        assert response.status_code == 200

    def test_get_fund_info(self, client, mock_fund_service):
        mock_fund_service.get_fund_info = AsyncMock(return_value={
            "code": "000001", "name": "华夏成长混合", "type": "混合型"
        })
        response = client.get("/api/funds/000001")
        assert response.status_code == 200

    def test_get_fund_info_not_found(self, client, mock_fund_service):
        mock_fund_service.get_fund_info = AsyncMock(return_value=None)
        response = client.get("/api/funds/999999")
        data = response.json()
        assert data["success"] is False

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
        from app.main import app
        app.dependency_overrides.clear()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"user_id": "test_user", "username": "test"}

        async def override_get_portfolio_service():
            return mock_portfolio_service

        from app.routers.portfolio import get_current_user, get_db
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

        return TestClient(app)

    def test_list_portfolio(self, client, mock_portfolio_service):
        mock_portfolio_service.get_portfolio = AsyncMock(return_value=[])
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
        mock_portfolio_service.update_item = AsyncMock(return_value=None)
        response = client.put("/api/portfolio/fake_id", json={"amount": 20000})
        data = response.json()
        assert data["success"] is False

    def test_delete_portfolio_item(self, client, mock_portfolio_service):
        mock_portfolio_service.delete_item = AsyncMock(return_value=True)
        response = client.delete("/api/portfolio/fake_id")
        assert response.status_code == 200

    def test_penetration(self, client, mock_portfolio_service):
        mock_portfolio_service.get_penetration = AsyncMock(return_value={
            "stocks": [], "summary": {"total_funds": 0, "total_stocks": 0, "total_value": 0}
        })
        response = client.get("/api/portfolio/penetration")
        assert response.status_code == 200

    def test_advice(self, client, mock_portfolio_service):
        mock_portfolio_service.get_advice = AsyncMock(return_value={
            "advice": "当前持仓结构合理"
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
        from app.main import app
        app.dependency_overrides.clear()

        async def override_get_db():
            return MagicMock()

        async def override_get_current_user():
            return {"user_id": "test_user", "username": "test"}

        async def override_get_rule_engine():
            return mock_rule_engine

        from app.routers.rules import get_current_user, get_db
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

        return TestClient(app)

    def test_list_rules(self, client, mock_rule_engine):
        mock_rule_engine.get_rules = AsyncMock(return_value=[])
        response = client.get("/api/rules")
        assert response.status_code == 200

    def test_create_rule(self, client, mock_rule_engine):
        mock_rule_engine.create_rule = AsyncMock(return_value={
            "_id": str(ObjectId()), "name": "测试规则", "type": "risk", "action": "alert"
        })
        response = client.post("/api/rules", json={
            "name": "测试规则", "type": "risk", "action": "alert"
        })
        assert response.status_code == 200

    def test_update_rule(self, client, mock_rule_engine):
        mock_rule_engine.update_rule = AsyncMock(return_value={
            "_id": str(ObjectId()), "name": "更新规则"
        })
        response = client.put("/api/rules/fake_id", json={"name": "更新规则"})
        assert response.status_code == 200

    def test_delete_rule(self, client, mock_rule_engine):
        mock_rule_engine.delete_rule = AsyncMock(return_value=True)
        response = client.delete("/api/rules/fake_id")
        assert response.status_code == 200

    def test_toggle_rule(self, client, mock_rule_engine):
        mock_rule_engine.toggle_rule = AsyncMock(return_value={"enabled": False})
        response = client.put("/api/rules/fake_id/toggle")
        assert response.status_code == 200

    def test_check_rules(self, client, mock_rule_engine):
        mock_rule_engine.check_all = AsyncMock(return_value={
            "triggered": False, "violations": []
        })
        response = client.post("/api/rules/check")
        assert response.status_code == 200

    def test_get_templates(self, client, mock_rule_engine):
        mock_rule_engine.get_default_templates = MagicMock(return_value=[
            {"name": "单股集中度监控", "type": "risk", "action": "alert"}
        ])
        response = client.get("/api/rules/templates")
        assert response.status_code == 200
