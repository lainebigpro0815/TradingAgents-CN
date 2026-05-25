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
        return FundService(akshare=MagicMock(), tiantian=MagicMock())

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
            with patch.object(fund_service.tiantian, 'get_manager_detail', new_callable=AsyncMock) as mock_detail:
                mock_detail.return_value = {}
                result = await fund_service.get_fund_manager("000001")
                assert result["name"] == "张三"

    @pytest.mark.asyncio
    async def test_screen_funds(self, fund_service):
        with patch.object(fund_service.akshare, 'screen_funds_4433', new_callable=AsyncMock) as mock_screen:
            mock_screen.return_value = []
            result = await fund_service.screen_funds({"use_4433": True})
            assert "funds" in result
            assert result["funds"] == []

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
            with patch.object(fund_service.tiantian, 'get_fund_rating', new_callable=AsyncMock) as mock_rating:
                mock_rating.return_value = {"stars": 5}
                with patch.object(fund_service.tiantian, 'get_category_ranking', new_callable=AsyncMock) as mock_rank:
                    mock_rank.return_value = {"rank": "10/100"}
                    result = await fund_service.get_fund_summary("000001")
                    assert "info" in result
                    assert "rating" in result
                    assert "ranking" in result


class AsyncCursorMock:
    """Mock MongoDB异步游标 — 支持 async for 和 to_list()"""

    def __init__(self, docs=None):
        self._docs = docs or []

    def __aiter__(self):
        self._iter = iter(self._docs)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration

    async def to_list(self, length=None):
        return list(self._docs)


def _make_mock_collection():
    """创建mock MongoDB collection，方法返回AsyncMock"""
    col = MagicMock()
    col.find.return_value.sort.return_value = AsyncCursorMock()
    col.find_one = AsyncMock()
    col.insert_one = AsyncMock()
    col.update_one = AsyncMock()
    col.delete_one = AsyncMock()
    return col


class TestPortfolioService:
    """PortfolioService 单元测试"""

    @pytest.fixture
    def mock_db(self):
        db = MagicMock()
        db.__getitem__ = MagicMock(return_value=_make_mock_collection())
        return db

    @pytest.fixture
    def portfolio_service(self, mock_db):
        rule_engine = MagicMock()
        rule_engine.check_all = AsyncMock(return_value=[])
        return PortfolioService(db=mock_db, fund_service=MagicMock(), rule_engine=rule_engine)

    @pytest.mark.asyncio
    async def test_list_portfolio(self, portfolio_service, mock_db):
        item = {
            "_id": ObjectId(), "user_id": "test_user", "fund_code": "000001",
            "fund_name": "华夏成长", "amount": 10000
        }
        mock_db["portfolio"].find.return_value.sort.return_value = AsyncCursorMock([item])
        result = await portfolio_service.list_items("test_user")
        assert len(result) == 1
        assert result[0]["fund_code"] == "000001"

    @pytest.mark.asyncio
    async def test_add_portfolio_item(self, portfolio_service, mock_db):
        data = {"fund_code": "000001", "fund_name": "华夏成长", "amount": 10000, "notes": ""}
        mock_db["portfolio"].insert_one.return_value.inserted_id = ObjectId()
        await portfolio_service.add_item("test_user", data)
        mock_db["portfolio"].insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_portfolio_item(self, portfolio_service, mock_db):
        mock_db["portfolio"].find_one.return_value = {
            "_id": ObjectId(), "user_id": "test_user", "fund_code": "000001"
        }
        mock_db["portfolio"].update_one.return_value.modified_count = 1
        result = await portfolio_service.update_item("test_user", "0123456789ab0123456789ab", {"amount": 20000})
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_portfolio_item(self, portfolio_service, mock_db):
        mock_db["portfolio"].find_one.return_value = {
            "_id": ObjectId(), "user_id": "test_user"
        }
        mock_db["portfolio"].delete_one.return_value.deleted_count = 1
        result = await portfolio_service.delete_item("test_user", "0123456789ab0123456789ab")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_penetration(self, portfolio_service, mock_db):
        mock_db["portfolio"].find.return_value.sort.return_value.to_list = AsyncMock(return_value=[])

        with patch.object(portfolio_service.fund_service, 'get_fund_holdings', new_callable=AsyncMock) as mock_hold:
            mock_hold.return_value = [{"stock_code": "600519", "stock_name": "贵州茅台", "ratio": 8.5}]
            result = await portfolio_service.get_penetration("test_user")
            assert "total_value" in result
            assert "underlying_stocks" in result

    @pytest.mark.asyncio
    async def test_get_advice_empty_portfolio(self, portfolio_service, mock_db):
        mock_db["portfolio"].find.return_value.sort.return_value.to_list = AsyncMock(return_value=[])
        result = await portfolio_service.get_advice("test_user")
        assert "items" in result
        assert "summary" in result


class TestRuleEngine:
    """RuleEngine 单元测试"""

    @pytest.fixture
    def mock_db(self):
        db = MagicMock()
        db.__getitem__ = MagicMock(return_value=_make_mock_collection())
        return db

    @pytest.fixture
    def rule_engine(self, mock_db):
        return RuleEngine(db=mock_db)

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
        assert rule_engine._compare(15, "gt", 10) is True
        assert rule_engine._compare(5, "gt", 10) is False

    def test_compare_lt(self, rule_engine):
        assert rule_engine._compare(5, "lt", 10) is True
        assert rule_engine._compare(15, "lt", 10) is False

    def test_compare_gte_lte(self, rule_engine):
        assert rule_engine._compare(10, "gte", 10) is True
        assert rule_engine._compare(10, "lte", 10) is True

    def test_compare_eq(self, rule_engine):
        assert rule_engine._compare(10, "eq", 10) is True
        assert rule_engine._compare(5, "eq", 10) is False

    @pytest.mark.asyncio
    async def test_check_all_no_triggers(self, rule_engine, sample_rule, mock_db):
        mock_db["trading_rules"].find.return_value.sort.return_value = AsyncCursorMock([sample_rule])
        result = await rule_engine.check_all("test_user", [], {"underlying_stocks": []})
        assert isinstance(result, list)
        assert len(result) == 1
        assert "triggered" in result[0]

    def test_get_default_templates(self, rule_engine):
        templates = rule_engine.DEFAULT_TEMPLATES
        assert len(templates) == 5
        assert templates[0]["name"] == "单股集中度风控"

    @pytest.mark.asyncio
    async def test_create_rule(self, rule_engine, mock_db):
        mock_db["trading_rules"].insert_one.return_value.inserted_id = ObjectId()
        data = {"name": "测试规则", "rule_type": "risk", "action": "减仓"}
        await rule_engine.create_rule("test_user", data)
        mock_db["trading_rules"].insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_rule_not_found(self, rule_engine, mock_db):
        mock_db["trading_rules"].update_one.return_value.modified_count = 0
        result = await rule_engine.update_rule("test_user", "0123456789ab0123456789ab", {"name": "new"})
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_rule(self, rule_engine, mock_db):
        mock_db["trading_rules"].delete_one.return_value.deleted_count = 1
        result = await rule_engine.delete_rule("test_user", "0123456789ab0123456789ab")
        assert result is True

    @pytest.mark.asyncio
    async def test_toggle_rule(self, rule_engine, mock_db):
        rule = {"_id": ObjectId(), "user_id": "test_user", "enabled": True}
        mock_db["trading_rules"].find_one = AsyncMock(return_value=rule)
        result = await rule_engine.toggle_rule("test_user", "0123456789ab0123456789ab")
        assert result is False
