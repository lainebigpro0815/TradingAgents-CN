"""
板块→基金代码映射 — 78个板块全覆盖

根据贝叶斯分析识别的瓶颈推荐对应的公募基金（ETF优先，主动基金为辅）。
"""

SECTOR_FUNDS: dict[str, list[dict]] = {
    # ═══════════ 科技/TMT ═══════════
    "半导体": [
        {"code": "512480", "name": "国联安半导体ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159995", "name": "华夏国证半导体芯片ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "008888", "name": "华夏半导体芯片ETF联接C", "type": "ETF联接", "fee": "0.60%"},
        {"code": "320007", "name": "诺安成长混合", "type": "主动", "fee": "1.50%"},
        {"code": "016501", "name": "嘉实半导体产业A", "type": "主动", "fee": "1.50%"},
    ],
    "半导体材料设备": [
        {"code": "159516", "name": "国泰中证半导体材料设备ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512480", "name": "国联安半导体ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "存储芯片": [
        {"code": "512480", "name": "国联安半导体ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159995", "name": "华夏国证半导体芯片ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "588200", "name": "嘉实科创板芯片ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "国产算力": [
        {"code": "159869", "name": "华夏中证动漫游戏ETF(算力关联)", "type": "ETF", "fee": "0.50%"},
        {"code": "516010", "name": "国泰中证全指通信设备ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "588200", "name": "嘉实科创板芯片ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "算力租赁": [
        {"code": "516010", "name": "国泰通信设备ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "CPO": [
        {"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159994", "name": "银华中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516010", "name": "国泰通信设备ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "通信": [
        {"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159994", "name": "银华中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "PCB": [
        {"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159994", "name": "银华中证5G通信ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159997", "name": "天弘中证电子ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "人工智能": [
        {"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "515070", "name": "华夏中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "161631", "name": "融通人工智能指数LOF", "type": "LOF", "fee": "1.00%"},
    ],
    "AI": [
        {"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "515070", "name": "华夏中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "AI应用": [
        {"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "516010", "name": "国泰通信设备ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159869", "name": "华夏中证动漫游戏ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "云计算": [
        {"code": "516510", "name": "易方达中证云计算ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159890", "name": "招商中证云计算ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "金融科技": [
        {"code": "516860", "name": "博时金融科技ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159851", "name": "华宝中证金融科技ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "脑机接口": [
        {"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "588000", "name": "华夏科创50ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "传媒游戏": [
        {"code": "159805", "name": "鹏华中证传媒ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512980", "name": "广发中证传媒ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159869", "name": "华夏中证动漫游戏ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "消费电子": [
        {"code": "159732", "name": "华夏国证消费电子ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "561600", "name": "华安中证消费电子ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "大科技": [
        {"code": "588000", "name": "华夏科创50ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515000", "name": "华宝中证科技龙头ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159807", "name": "易方达中证科技50ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "机器人": [
        {"code": "562500", "name": "华夏中证机器人ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159770", "name": "易方达中证机器人ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "商业航天": [
        {"code": "512660", "name": "国泰中证军工ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512680", "name": "广发中证军工ETF", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 新能源/制造 ═══════════
    "新能源": [
        {"code": "516160", "name": "南方中证新能源ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159875", "name": "易方达中证新能源ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "400015", "name": "东方新能源汽车混合", "type": "主动", "fee": "1.50%"},
    ],
    "光伏": [
        {"code": "515790", "name": "华泰柏瑞中证光伏ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159857", "name": "天弘中证光伏ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "011103", "name": "天弘中证光伏C", "type": "ETF联接", "fee": "0.60%"},
    ],
    "储能": [
        {"code": "159861", "name": "国泰中证储能ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516160", "name": "南方中证新能源ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "固态电池": [
        {"code": "516160", "name": "南方中证新能源ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159875", "name": "易方达中证新能源ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "锂矿": [
        {"code": "159840", "name": "工银瑞信稀有金属ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516160", "name": "南方中证新能源ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "汽车整车": [
        {"code": "516110", "name": "国泰中证800汽车ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159850", "name": "华夏中证新能源车ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "001156", "name": "申万菱信新能源汽车", "type": "主动", "fee": "1.50%"},
    ],
    "先进制造": [
        {"code": "515000", "name": "华宝中证科技龙头ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515880", "name": "国泰中证通信设备ETF(制造)", "type": "ETF", "fee": "0.50%"},
        {"code": "159611", "name": "广发中证全指电力ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "电网设备": [
        {"code": "159611", "name": "广发中证全指电力ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "561560", "name": "华泰柏瑞电力ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "可控核聚变": [
        {"code": "159611", "name": "广发中证全指电力ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "562500", "name": "华夏机器人ETF(关联)", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 消费 ═══════════
    "消费": [
        {"code": "159928", "name": "汇添富中证主要消费ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512600", "name": "嘉实中证主要消费ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "110022", "name": "易方达消费行业股票", "type": "主动", "fee": "1.50%"},
    ],
    "食品饮料": [
        {"code": "159843", "name": "招商国证食品饮料ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515170", "name": "华夏中证细分食品ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "001631", "name": "天弘中证食品饮料A", "type": "ETF联接", "fee": "1.00%"},
    ],
    "白酒": [
        {"code": "512690", "name": "鹏华中证酒ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "161725", "name": "招商中证白酒指数LOF", "type": "LOF", "fee": "1.00%"},
        {"code": "012414", "name": "招商中证白酒C", "type": "LOF", "fee": "1.00%"},
    ],
    "家用电器": [
        {"code": "561120", "name": "富国中证全指家电ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159996", "name": "国泰中证家电ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "农林牧渔": [
        {"code": "159865", "name": "国泰中证畜牧养殖ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516670", "name": "招商中证畜牧ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "沪港深消费": [
        {"code": "517550", "name": "招商中证沪港深消费ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159928", "name": "汇添富中证主要消费ETF", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 医药 ═══════════
    "医药": [
        {"code": "512010", "name": "易方达沪深300医药ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159938", "name": "广发中证全指医药ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "000913", "name": "农银医疗保健股票", "type": "主动", "fee": "1.50%"},
        {"code": "003095", "name": "中欧医疗健康混合A", "type": "主动", "fee": "1.50%"},
    ],
    "创新药": [
        {"code": "159992", "name": "银华中证创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515120", "name": "广发中证创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "006229", "name": "中欧医疗创新股票C", "type": "主动", "fee": "1.50%"},
    ],
    "港创新药": [
        {"code": "513120", "name": "广发中证香港创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159892", "name": "华夏恒生香港生物科技ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "医疗": [
        {"code": "512170", "name": "华宝中证医疗ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159828", "name": "国泰中证医疗ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "003095", "name": "中欧医疗健康混合A", "type": "主动", "fee": "1.50%"},
    ],
    "海外医药": [
        {"code": "513120", "name": "广发中证香港创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159892", "name": "华夏恒生香港生物科技ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "000369", "name": "广发全球医疗保健(QDII)", "type": "QDII", "fee": "1.50%"},
    ],

    # ═══════════ 金融/红利 ═══════════
    "银行": [
        {"code": "512800", "name": "华宝中证银行ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515020", "name": "华夏中证银行ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "001594", "name": "天弘中证银行ETF联接A", "type": "ETF联接", "fee": "1.00%"},
    ],
    "证券保险": [
        {"code": "512880", "name": "国泰中证证券ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512070", "name": "易方达沪深300非银ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "红利": [
        {"code": "510880", "name": "华泰柏瑞红利ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159726", "name": "华夏中证红利质量ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "501029", "name": "华宝标普红利LOF", "type": "LOF", "fee": "1.00%"},
    ],
    "红利低波": [
        {"code": "512890", "name": "华泰柏瑞红利低波ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "563020", "name": "易方达中证红利低波ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "港股红利": [
        {"code": "513630", "name": "摩根标普港股通红利ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159726", "name": "华夏中证红利质量ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "现金流": [
        {"code": "510880", "name": "华泰柏瑞红利ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159919", "name": "嘉实沪深300ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "金融科技": [
        {"code": "516860", "name": "博时金融科技ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159851", "name": "华宝中证金融科技ETF", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 资源/周期 ═══════════
    "黄金": [
        {"code": "518880", "name": "华安黄金ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159934", "name": "易方达黄金ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "002610", "name": "博时黄金ETF联接A", "type": "ETF联接", "fee": "0.60%"},
    ],
    "黄金股": [
        {"code": "517400", "name": "国泰中证黄金产业ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159880", "name": "有色龙头ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "有色金属": [
        {"code": "512400", "name": "南方中证有色金属ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159871", "name": "银华中证有色金属ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "稀土永磁": [
        {"code": "516780", "name": "华泰柏瑞稀土ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159713", "name": "富国中证稀土ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "煤炭": [
        {"code": "515220", "name": "国泰中证煤炭ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159930", "name": "能源ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "钢铁": [
        {"code": "515210", "name": "国泰中证钢铁ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "168203", "name": "中融国证钢铁LOF", "type": "LOF", "fee": "1.00%"},
    ],
    "油气资源": [
        {"code": "159697", "name": "鹏华国证石油天然气ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "162411", "name": "华宝标普油气(QDII)", "type": "QDII", "fee": "1.50%"},
    ],
    "化工": [
        {"code": "159870", "name": "鹏华中证细分化工ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516020", "name": "华宝中证化工ETF", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 基建/公用 ═══════════
    "电力": [
        {"code": "159611", "name": "广发中证全指电力ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "561560", "name": "华泰柏瑞电力ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "基建": [
        {"code": "516950", "name": "银华中证基建ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159619", "name": "国泰中证基建ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "交通运输": [
        {"code": "159662", "name": "南方国证交通运输ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "516590", "name": "智能电车ETF(交运关联)", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 军工 ═══════════
    "军工": [
        {"code": "512660", "name": "国泰中证军工ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "512680", "name": "广发中证军工ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "001475", "name": "易方达国防军工混合", "type": "主动", "fee": "1.50%"},
    ],

    # ═══════════ 地产/养老 ═══════════
    "房地产": [
        {"code": "512200", "name": "南方中证房地产ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159768", "name": "银华中证房地产ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "养老产业": [
        {"code": "516310", "name": "易方达中证养老ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "512170", "name": "华宝中证医疗ETF(养老关联)", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 宽基指数 ═══════════
    "沪深300": [
        {"code": "510300", "name": "华泰柏瑞沪深300ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159919", "name": "嘉实沪深300ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "110020", "name": "易方达沪深300ETF联接A", "type": "ETF联接", "fee": "0.60%"},
    ],
    "中证500": [
        {"code": "510500", "name": "南方中证500ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159922", "name": "嘉实中证500ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "上证50": [
        {"code": "510050", "name": "华夏上证50ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "510710", "name": "博时上证50ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "创业板": [
        {"code": "159915", "name": "易方达创业板ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159949", "name": "华安创业板50ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "科创板": [
        {"code": "588000", "name": "华夏科创50ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "588080", "name": "易方达科创50ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "双创50": [
        {"code": "159781", "name": "易方达中证双创50ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "159780", "name": "南方中证双创50ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "北证": [
        {"code": "159899", "name": "招商中证北证50ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "588020", "name": "易方达北证50成份ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "微盘股": [
        {"code": "159531", "name": "南方中证2000ETF(微盘)", "type": "ETF", "fee": "0.15%"},
        {"code": "563300", "name": "华泰柏瑞中证2000增强ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "小微盘量化": [
        {"code": "159531", "name": "南方中证2000ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "563300", "name": "华泰柏瑞中证2000增强ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "蓝筹": [
        {"code": "510300", "name": "华泰柏瑞沪深300ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "510050", "name": "华夏上证50ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "大科技": [
        {"code": "588000", "name": "华夏科创50ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515000", "name": "华宝中证科技龙头ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "量化": [
        {"code": "510500", "name": "南方中证500ETF(量化基准)", "type": "ETF", "fee": "0.15%"},
        {"code": "159915", "name": "易方达创业板ETF", "type": "ETF", "fee": "0.15%"},
    ],

    # ═══════════ 港股/海外 ═══════════
    "恒生": [
        {"code": "159920", "name": "华夏恒生ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "513660", "name": "华夏沪港通恒生ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "恒生科技": [
        {"code": "513180", "name": "华夏恒生科技ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159741", "name": "嘉实恒生科技ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "012349", "name": "华夏恒生科技ETF联接C", "type": "ETF联接", "fee": "0.60%"},
    ],
    "港股红利": [
        {"code": "513630", "name": "摩根标普港股通红利ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "标普": [
        {"code": "513500", "name": "博时标普500ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159655", "name": "华夏标普500ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "亚太": [
        {"code": "159866", "name": "工银瑞信日经225ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "513500", "name": "博时标普500ETF(亚太关联)", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ 固收/债基 ═══════════
    "债基": [
        {"code": "511260", "name": "国泰上证10年国债ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "000086", "name": "南方中债1-3年国开债A", "type": "指数债基", "fee": "0.30%"},
        {"code": "003376", "name": "广发中债7-10年国开债A", "type": "指数债基", "fee": "0.30%"},
    ],
    "可转债": [
        {"code": "511380", "name": "博时可转债ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "006483", "name": "广发可转债债券C", "type": "主动", "fee": "0.80%"},
    ],
    "货币基金": [
        {"code": "511880", "name": "银华日利货币ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "511990", "name": "华宝添益货币ETF", "type": "ETF", "fee": "0.15%"},
        {"code": "000905", "name": "鹏华安盈宝货币", "type": "货币", "fee": "0.15%"},
    ],
    "混债": [
        {"code": "000017", "name": "财通可持续混合(偏债)", "type": "主动", "fee": "1.20%"},
        {"code": "002361", "name": "国富恒瑞债券A", "type": "主动", "fee": "0.80%"},
    ],

    # ═══════════ 小众主题 ═══════════
    "港创新药": [
        {"code": "513120", "name": "广发中证香港创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159892", "name": "华夏恒生香港生物科技ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "海外医药": [
        {"code": "513120", "name": "广发中证香港创新药ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "000369", "name": "广发全球医疗保健(QDII)", "type": "QDII", "fee": "1.50%"},
    ],
    "沪港深消费": [
        {"code": "517550", "name": "招商中证沪港深消费ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "现金流": [
        {"code": "510880", "name": "华泰柏瑞红利ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "159919", "name": "嘉实沪深300ETF", "type": "ETF", "fee": "0.15%"},
    ],
    "商业航天": [
        {"code": "512660", "name": "国泰中证军工ETF", "type": "ETF", "fee": "0.50%"},
    ],
    "可控核聚变": [
        {"code": "159611", "name": "广发中证全指电力ETF", "type": "ETF", "fee": "0.50%"},
        {"code": "515790", "name": "华泰柏瑞光伏ETF(关联)", "type": "ETF", "fee": "0.50%"},
    ],

    # ═══════════ aliases ═══════════
    "AI": [{"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"}],
    "AI应用": [{"code": "159819", "name": "易方达中证人工智能ETF", "type": "ETF", "fee": "0.15%"}],
    "CPO": [{"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"}],
    "PCB": [{"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"}],
    "国产算力": [{"code": "588200", "name": "嘉实科创板芯片ETF", "type": "ETF", "fee": "0.50%"}],
    "算力租赁": [{"code": "515050", "name": "华夏中证5G通信ETF", "type": "ETF", "fee": "0.50%"}],
    "大科技": [{"code": "588000", "name": "华夏科创50ETF", "type": "ETF", "fee": "0.50%"}],
    "锂矿": [{"code": "159840", "name": "工银稀有金属ETF", "type": "ETF", "fee": "0.50%"}],
    "固态电池": [{"code": "516160", "name": "南方新能源ETF", "type": "ETF", "fee": "0.15%"}],
    "小微盘量化": [{"code": "159531", "name": "南方中证2000ETF", "type": "ETF", "fee": "0.15%"}],
    "量化": [{"code": "510500", "name": "南方中证500ETF", "type": "ETF", "fee": "0.15%"}],
    "蓝筹": [{"code": "510300", "name": "华泰柏瑞沪深300ETF", "type": "ETF", "fee": "0.15%"}],
}


def recommend_funds(sector_name: str, bottleneck_name: str = "", max_results: int = 5) -> list[dict]:
    """根据板块名推荐基金代码"""
    funds = SECTOR_FUNDS.get(sector_name, [])

    if not funds:
        for key, val in SECTOR_FUNDS.items():
            if sector_name in key or key in sector_name:
                funds = val
                break

    if not funds:
        return [{"code": "510300", "name": "华泰柏瑞沪深300ETF", "type": "ETF",
                  "fee": "0.15%", "reason": f"未找到「{sector_name}」专属基金，推荐大盘宽基替代"}]

    result = []
    for f in funds[:max_results]:
        entry = {**f}
        entry["reason"] = f"覆盖「{bottleneck_name or sector_name}」相关产业链"
        result.append(entry)

    return result


def get_all_sectors() -> list[str]:
    """返回所有支持的板块"""
    return sorted(SECTOR_FUNDS.keys())
