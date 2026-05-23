"""基金服务层单元测试"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timezone
from bson import ObjectId

from app.services.fund_service import FundService
from app.services.portfolio_service import PortfolioService
from app.services.rule_engine import RuleEngine


class TestFundService:
    """FundService 单元测试"""

    @pytest.fixture
    def fund_service(self):
        return FundService()

    @pytest.mark.asyncio
    async def test_get_fund_info(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_info', new_callable=AsyncMock) as mock_info:
            mock_info.return_value = {"code": "000001", "name": "华夏成长混合", "type": "混合型"}
            result = await fund_service.get_fund_info("000001")
            assert result["code"] == "000001"
            assert result["name"] == "华夏成长混合"

    @pytest.mark.asyncio
    async def test_get_fund_nav(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_nav', new_callable=AsyncMock) as mock_nav:
            mock_nav.return_value = [{"date": "2026-01-15", "nav": 1.5, "acc_nav": 2.3}]
            result = await fund_service.get_fund_nav("000001")
            assert len(result) == 1
            assert result[0]["nav"] == 1.5

    @pytest.mark.asyncio
    async def test_get_fund_holdings(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_holdings', new_callable=AsyncMock) as mock_hold:
            mock_hold.return_value = [{"stock_code": "600519", "stock_name": "贵州茅台", "ratio": 8.5}]
            result = await fund_service.get_fund_holdings("000001")
            assert len(result) == 1
            assert result[0]["stock_code"] == "600519"

    @pytest.mark.asyncio
    async def test_get_fund_holdings_with_year(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_holdings', new_callable=AsyncMock) as mock_hold:
            mock_hold.return_value = []
            result = await fund_service.get_fund_holdings("000001", year="2025")
            assert result == []

    @pytest.mark.asyncio
    async def test_get_fund_manager(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_manager', new_callable=AsyncMock) as mock_mgr:
            mock_mgr.return_value = {"name": "张三", "tenure": "5年"}
            result = await fund_service.get_fund_manager("000001")
            assert result["name"] == "张三"

    @pytest.mark.asyncio
    async def test_screen_funds(self, fund_service):
        with patch.object(fund_service.akshare, 'screen_funds', new_callable=AsyncMock) as mock_screen:
            mock_screen.return_value = []
            result = await fund_service.screen_funds(use_4433=True)
            assert result == []

    @pytest.mark.asyncio
    async def test_get_categories(self, fund_service):
        with patch.object(fund_service.tiantian, 'get_fund_categories', new_callable=AsyncMock) as mock_cat:
            mock_cat.return_value = ["股票型", "混合型", "债券型"]
            result = await fund_service.get_categories()
            assert "股票型" in result

    @pytest.mark.asyncio
    async def test_get_fund_summary(self, fund_service):
        with patch.object(fund_service.akshare, 'get_fund_info', new_callable=AsyncMock) as mock_info:
            mock_info.return_value = {"code": "000001", "name": "华夏成长", "type": "混合型"}
            with patch.object(fund_service.akshare, 'get_fund_nav', new_callable=AsyncMock) as mock_nav:
                mock_nav.return_value = [{"date": "2026-01-15", "nav": 1.5}]
                result = await fund_service.get_fund_summary("000001")
                assert "info" in result
                assert "nav" in result


class TestPortfolioService:
    """PortfolioService 单元测试"""

    @pytest.fixture
    def mock_db(self):
        return MagicMock()

    @pytest.fixture
    def portfolio_service(self, mock_db):
        return PortfolioService(db=mock_db)

    @pytest.mark.asyncio
    async def test_list_portfolio(self, portfolio_service, mock_db):
        item = {
            "_id": ObjectId(), "user_id": "test_user", "fund_code": "000001",
            "fund_name": "华夏成长", "amount": 10000
        }
        mock_db.portfolio.find.return_value.sort.return_value.to_list = AsyncMock(return_value=[item])
        result = await portfolio_service.get_portfolio("test_user")
        assert len(result) == 1
        assert result[0]["fund_code"] == "000001"

    @pytest.mark.asyncio
    async def test_add_portfolio_item(self, portfolio_service, mock_db):
        data = {"fund_code": "000001", "fund_name": "华夏成长", "amount": 10000, "notes": ""}
        mock_db.portfolio.insert_one = AsyncMock()
        mock_db.portfolio.insert_one.return_value.inserted_id = ObjectId()
        await portfolio_service.add_item("test_user", data)
        mock_db.portfolio.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_portfolio_item(self, portfolio_service, mock_db):
        mock_db.portfolio.find_one = AsyncMock(return_value={
            "_id": ObjectId(), "user_id": "test_user", "fund_code": "000001"
        })
        mock_db.portfolio.update_one = AsyncMock()
        await portfolio_service.update_item("fake_id", "test_user", {"amount": 20000})
        mock_db.portfolio.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_portfolio_item(self, portfolio_service, mock_db):
        mock_db.portfolio.find_one = AsyncMock(return_value={
            "_id": ObjectId(), "user_id": "test_user"
        })
        mock_db.portfolio.delete_one = AsyncMock()
        result = await portfolio_service.delete_item("fake_id", "test_user")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_penetration(self, portfolio_service, mock_db):
        item = {
            "_id": ObjectId(), "user_id": "test_user", "fund_code": "000001",
            "fund_name": "华夏成长", "amount": 10000
        }
        mock_db.portfolio.find.return_value.to_list = AsyncMock(return_value=[item])

        with patch.object(portfolio_service.fund_service, 'get_fund_holdings', new_callable=AsyncMock) as mock_hold:
            mock_hold.return_value = [{"stock_code": "600519", "stock_name": "贵州茅台", "ratio": 8.5}]
            result = await portfolio_service.get_penetration("test_user")
            assert "stocks" in result
            assert "summary" in result

    @pytest.mark.asyncio
    async def test_get_advice_empty_portfolio(self, portfolio_service, mock_db):
        mock_db.portfolio.find.return_value.to_list = AsyncMock(return_value=[])
        result = await portfolio_service.get_advice("test_user")
        assert "advice" in result


class TestRuleEngine:
    """RuleEngine 单元测试"""

    @pytest.fixture
    def mock_db(self):
        return MagicMock()

    @pytest.fixture
    def rule_engine(self, mock_db):
        engine = RuleEngine(db=mock_db)
        engine._portfolio_service = MagicMock()
        return engine

    @pytest.fixture
    def sample_rule(self):
        return {
            "_id": ObjectId(),
            "name": "单股集中度监控",
            "type": "risk",
            "action": "alert",
            "enabled": True,
            "priority": 10,
            "config": {
                "condition": {"field": "single_stock_exposure", "operator": ">", "threshold": 10}
            },
            "description": "监控单只股票占比不超过10%",
        }

    def test_compare_gt(self, rule_engine):
        assert rule_engine._compare(15, ">", 10) is True
        assert rule_engine._compare(5, ">", 10) is False

    def test_compare_lt(self, rule_engine):
        assert rule_engine._compare(5, "<", 10) is True
        assert rule_engine._compare(15, "<", 10) is False

    def test_compare_gte_lte(self, rule_engine):
        assert rule_engine._compare(10, ">=", 10) is True
        assert rule_engine._compare(10, "<=", 10) is True

    def test_compare_eq(self, rule_engine):
        assert rule_engine._compare(10, "==", 10) is True
        assert rule_engine._compare(5, "==", 10) is False

    @pytest.mark.asyncio
    async def test_check_all_no_triggers(self, rule_engine, sample_rule, mock_db):
        mock_db.rules.find.return_value.to_list = AsyncMock(return_value=[sample_rule])
        rule_engine._portfolio_service.get_portfolio = AsyncMock(return_value=[
            {"fund_code": "000001", "fund_name": "test", "amount": 10000}
        ])
        result = await rule_engine.check_all("test_user")
        assert "triggered" in result
        assert "violations" in result

    def test_get_default_templates(self, rule_engine):
        templates = rule_engine.get_default_templates()
        assert len(templates) == 5
        assert templates[0]["name"] == "单股集中度监控"

    @pytest.mark.asyncio
    async def test_create_rule(self, rule_engine, mock_db):
        mock_db.rules.insert_one = AsyncMock()
        mock_db.rules.insert_one.return_value.inserted_id = ObjectId()
        data = {"name": "测试规则", "type": "risk", "action": "alert"}
        await rule_engine.create_rule("test_user", data)
        mock_db.rules.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_rule_not_found(self, rule_engine, mock_db):
        mock_db.rules.find_one = AsyncMock(return_value=None)
        result = await rule_engine.update_rule("fake_id", "test_user", {"name": "new"})
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_rule(self, rule_engine, mock_db):
        mock_db.rules.find_one = AsyncMock(return_value={
            "_id": ObjectId(), "user_id": "test_user"
        })
        mock_db.rules.delete_one = AsyncMock()
        result = await rule_engine.delete_rule("fake_id", "test_user")
        assert result is True

    @pytest.mark.asyncio
    async def test_toggle_rule(self, rule_engine, mock_db):
        rule = {"_id": ObjectId(), "user_id": "test_user", "enabled": True}
        mock_db.rules.find_one = AsyncMock(return_value=rule)
        mock_db.rules.update_one = AsyncMock()
        result = await rule_engine.toggle_rule("fake_id", "test_user")
        assert result == {"enabled": False}
