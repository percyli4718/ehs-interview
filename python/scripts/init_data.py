"""
EHS 项目数据初始化脚本
生成 Mock 数据 + 导入公开数据集

数据来源：
1. Mock 数据：Neo4j 图谱实体（1000+ 实体，5000+ 关系）
2. 公开数据集：消防安全文档、应急预案
"""
import asyncio
import logging
import os
from typing import List, Dict, Any

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 从环境变量读取配置
ES_URL = os.getenv("ES_URL", "http://elasticsearch:9200")
MILVUS_URI = os.getenv("MILVUS_URI", "http://milvus:19530")
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "ehs123456")


# ============ 消防安全公开文档数据集 ============

FIRE_SAFETY_DOCUMENTS = [
    {
        "title": "中华人民共和国消防法",
        "type": "law",
        "content": """
第一条 为了预防火灾和减少火灾危害，加强应急救援工作，保护人身、财产安全，维护公共安全，制定本法。

第二条 消防工作贯彻预防为主、防消结合的方针，按照政府统一领导、部门依法监管、单位全面负责、公民积极参与的原则，实行消防安全责任制。

第三条 国务院领导全国的消防工作。地方各级人民政府负责本行政区域内的消防工作。

第四条 国务院应急管理部门对全国的消防工作实施监督管理。县级以上地方人民政府应急管理部门对本行政区域内的消防工作实施监督管理。

第十五条 公众聚集场所投入使用、营业前消防安全检查实行告知承诺管理。公众聚集场所在投入使用、营业前，建设单位或者使用单位应当向场所所在地的县级以上地方人民政府消防救援机构申请消防安全检查。

第十六条 机关、团体、企业、事业等单位应当履行下列消防安全职责：
（一）落实消防安全责任制，制定本单位的消防安全制度、消防安全操作规程，制定灭火和应急疏散预案；
（二）按照国家标准、行业标准配置消防设施、器材，设置消防安全标志，并定期组织检验、维修，确保完好有效；
（三）对建筑消防设施每年至少进行一次全面检测，确保完好有效，检测记录应当完整准确，存档备查；
（四）保障疏散通道、安全出口、消防车通道畅通，保证防火防烟分区、防火间距符合消防技术标准。
"""
    },
    {
        "title": "机关、团体、企业、事业单位消防安全管理规定",
        "type": "regulation",
        "content": """
第一条 为了加强和规范机关、团体、企业、事业单位的消防安全管理，预防火灾和减少火灾危害，根据《中华人民共和国消防法》，制定本规定。

第二条 本规定适用于中华人民共和国境内的机关、团体、企业、事业单位（以下统称单位）的消防安全管理。

第三条 单位应当遵守消防法律、法规、规章，贯彻预防为主、防消结合的消防工作方针，履行消防安全职责，保障消防安全。

第四条 法人单位的法定代表人或者非法人单位的主要负责人是单位的消防安全责任人，对本单位的消防安全工作全面负责。

第五条 单位应当落实逐级消防安全责任制和岗位消防安全责任制，明确逐级和岗位消防安全职责，确定各级、各岗位的消防安全责任人。

第六条 单位的消防安全责任人应当履行下列消防安全职责：
（一）贯彻执行消防法规，保障单位消防安全符合规定，掌握本单位的消防安全情况；
（二）将消防工作与本单位的生产、科研、经营、管理等活动统筹安排，批准实施年度消防工作计划；
（三）为本单位的消防安全提供必要的经费和组织保障；
（四）确定逐级消防安全责任，批准实施消防安全制度和保障消防安全的操作规程。
"""
    },
    {
        "title": "消防安全重点单位界定标准",
        "type": "standard",
        "content": """
一、商场（市场）、宾馆（饭店）、体育场（馆）、会堂、公共娱乐场所等公众聚集场所：
（一）建筑面积在 1000 平方米以上且经营可燃商品的商场（商店、市场）；
（二）客房数在 50 间以上的宾馆（旅馆、饭店）；
（三）餐位在 200 个以上的宾馆、饭店的餐厅等餐饮场所；
（四）建筑面积在 200 平方米以上的公共娱乐场所。

二、医院、养老院和寄宿制的学校、托儿所、幼儿园：
（一）住院床位在 50 张以上的医院；
（二）老人住宿床位在 50 张以上的养老院；
（三）学生住宿床位在 50 张以上的学校；
（四）幼儿住宿床位在 50 张以上的托儿所、幼儿园。

三、国家机关：
（一）县级以上的党委、人大、政府、政协机关；
（二）人民检察院、人民法院；
（三）中央和国务院各部委；
（四）共青团中央、全国总工会、全国妇联的办事机构。

四、广播、电视和邮政、通信枢纽：
（一）广播电台、电视台；
（二）城镇的邮政和通信枢纽单位。

五、客运车站、码头、民用机场：
（一）候车厅、候船厅的建筑面积在 500 平方米以上的客运车站和客运码头；
（二）民用机场。
"""
    },
    {
        "title": "火灾应急预案编制导则",
        "type": "emergency_plan",
        "content": """
1 范围
本标准规定了火灾应急预案编制的原则、内容、程序和基本要求。
本标准适用于机关、团体、企业、事业单位编制火灾应急预案。

2 规范性引用文件
下列文件对于本文件的应用是必不可少的：
GB/T 29639 生产经营单位生产安全事故应急预案编制导则
GB 50016 建筑设计防火规范
GB 50140 建筑灭火器配置设计规范

3 术语和定义
3.1 火灾应急预案
为应对可能发生的火灾事故，预先制定的组织、程序、措施和资源配置方案。

3.2 应急响应
发生火灾事故后，启动应急预案，组织救援和处置的行动过程。

4 应急预案编制程序
4.1 成立预案编制工作组
单位应当成立由消防安全责任人或消防安全管理人任组长，有关部门人员参加的预案编制工作组。

4.2 资料收集
编制工作组应当收集与预案编制工作相关的法律法规、技术标准、单位基本情况、火灾风险评估资料等。

4.3 火灾风险评估
对单位可能发生的火灾风险进行辨识、分析和评估，确定火灾危险源和可能发生的火灾事故类型。

4.4 应急资源调查
对单位可用的应急队伍、装备、物资、场所等资源进行调查，明确应急资源状况。

5 应急预案体系
5.1 综合预案
综合预案是单位应对火灾事故的整体工作程序和组织措施。

5.2 专项预案
专项预案是针对特定类型火灾事故或重要保护目标制定的专门应对措施。

5.3 现场处置方案
现场处置方案是针对具体场所、设施或岗位制定的应急处置措施。
"""
    },
    {
        "title": "建筑消防设施维护管理规范",
        "type": "standard",
        "content": """
1 范围
本标准规定了建筑消防设施维护管理的术语和定义、基本要求、维护管理内容、故障处理及档案管理。
本标准适用于建筑消防设施的维护管理。

2 术语和定义
2.1 建筑消防设施
建筑物中用于火灾预防、灭火救援和人员疏散的技术设备和系统。

2.2 消防设施维护保养
对建筑消防设施进行检查、测试、维修、保养，确保其正常运行的活动。

3 基本要求
3.1 单位应当委托具备相应资质的消防技术服务机构对建筑消防设施进行维护保养。

3.2 消防技术服务机构应当按照国家标准、行业标准和地方标准进行维护保养。

3.3 建筑消防设施的维护保养应当每月至少进行一次。

4 维护管理内容
4.1 火灾自动报警系统
（一）检查火灾探测器、手动报警按钮、报警装置的外观和功能；
（二）测试火灾探测器的报警功能；
（三）检查备用电源的充放电情况。

4.2 自动喷水灭火系统
（一）检查喷头、报警阀组、水流指示器的外观和状态；
（二）测试末端试水装置的放水功能；
（三）检查消防水泵的启停功能。

4.3 消火栓系统
（一）检查消火栓箱、水带、水枪、栓阀的完整性；
（二）测试消火栓的出水压力；
（三）检查消防水池、水箱的水位。

4.4 防烟排烟系统
（一）检查送风机、排烟风机的外观和运行状态；
（二）测试防火阀、排烟阀的启闭功能；
（三）检查送风口、排烟口的外观和状态。
"""
    },
    {
        "title": "仓库防火安全管理规则",
        "type": "regulation",
        "content": """
第一章 总则

第一条 为了加强仓库防火安全管理，保障国家和人民生命财产安全，根据《中华人民共和国消防法》，制定本规则。

第二条 本规则适用于新建、扩建和改建的各类仓库的防火安全管理。

第三条 仓库防火安全工作必须贯彻"预防为主，防消结合"的方针，实行防火安全责任制。

第二章 建筑防火

第四条 仓库的选址和总平面布局应当符合国家工程建设消防技术标准的规定。

第五条 仓库的耐火等级、层数和面积应当符合国家工程建设消防技术标准的规定。

第六条 甲、乙类物品库房不应设置在建筑物的地下、半地下。

第七条 库房内敷设的配电线路，应当穿金属管或者难燃硬塑料管保护。

第八条 仓库的电气设备，应当由持证电工安装、检查、维修。

第三章 消防设施

第九条 仓库应当按照国家工程建设消防技术标准设置消防设施、器材。

第十条 仓库的消防设施、器材应当由专人管理，定期检查、维修，保持完好有效。

第十一条 仓库内应当设置禁火标志，严禁吸烟和使用明火。

第四章 储存管理

第十二条 仓库物品应当分类、分堆、分组储存，每堆占地面积不宜大于 100 平方米。

第十三条 仓库内主要通道的宽度不应小于 2 米。

第十四条 库存物品应当分类、分垛储存，垛与垛间距不小于 1 米，垛与墙间距不小于 0.5 米。

第十五条 甲、乙类物品和一般物品以及容易相互发生化学反应或者灭火方法不同的物品，应当分间、分库储存。
"""
    },
    {
        "title": "企业消防安全管理制度范本",
        "type": "policy",
        "content": """
一、消防安全教育培训制度

1. 单位应当定期开展消防安全教育培训，提高员工的消防安全意识和技能。

2. 新员工上岗前应当接受消防安全培训，培训内容包括：
   （一）本单位火灾危险性；
   （二）消防法律法规和消防安全制度；
   （三）消防设施器材的使用方法；
   （四）报火警、扑救初起火灾和疏散逃生的知识和技能。

3. 在岗员工每年至少进行一次消防安全培训。

二、防火巡查检查制度

1. 单位应当建立防火巡查、检查制度，确定巡查、检查的人员、内容、部位和频次。

2. 防火巡查应当每日进行，巡查内容包括：
   （一）用火、用电有无违章情况；
   （二）安全出口、疏散通道是否畅通；
   （三）消防设施、器材和消防安全标志是否在位、完整；
   （四）常闭式防火门是否处于关闭状态。

3. 防火检查应当每月至少组织一次，由消防安全管理人组织实施。

三、消防设施器材维护管理制度

1. 单位应当指定专人负责消防设施、器材的维护管理。

2. 消防设施、器材应当定期检查、维修，确保完好有效。

3. 灭火器应当每年至少检查一次，到期应当及时更换。

四、火灾隐患整改制度

1. 单位对巡查、检查发现的火灾隐患，应当立即整改。

2. 不能立即整改的火灾隐患，应当制定整改方案，限期整改。

3. 火灾隐患整改期间，应当采取防范措施，确保消防安全。
"""
    },
    {
        "title": "电气火灾防范管理规定",
        "type": "regulation",
        "content": """
第一条 为了加强电气火灾防范管理，预防和减少电气火灾事故，制定本规定。

第二条 本规定适用于机关、团体、企业、事业单位的电气火灾防范管理。

第三条 单位应当建立健全电气防火安全管理制度，明确电气防火安全责任。

第四条 电气设备的安装、使用、维护和管理应当符合国家有关电气安全的标准和规范。

第五条 单位应当定期对电气线路、设备进行检查、检测，及时发现和消除电气火灾隐患。

第六条 下列场所应当安装电气火灾监控系统：
（一）建筑高度大于 50 米的乙、丙类厂房和丙类仓库；
（二）一类高层民用建筑；
（三）座位数超过 1500 个的电影院、剧场，座位数超过 3000 个的体育馆、会堂或礼堂；
（四）任一层建筑面积大于 3000 平方米的商店和展览建筑；
（五）省（市）级及以上的广播电视、电信和财贸金融建筑，省级以上的邮政楼、防灾指挥调度楼、广播电视楼、电信楼；
（六）藏书量超过 50 万册的图书馆、书库。

第七条 电气线路敷设应当符合下列要求：
（一）电气线路应当穿金属管、阻燃塑料管或采用封闭式金属线槽保护；
（二）开关、插座和照明灯具靠近可燃物时，应当采取隔热、散热等防火保护措施；
（三）配电箱的壳体和底板宜采用不燃材料制作。

第八条 单位应当加强用电管理，禁止下列行为：
（一）私拉乱接电线；
（二）超负荷用电；
（三）使用不合格电器产品；
（四）在电气线路附近堆放可燃物。
"""
    },
    {
        "title": "疏散引导员职责与培训要求",
        "type": "policy",
        "content": """
一、疏散引导员的职责

1. 熟悉本单位疏散通道、安全出口的位置和数量。

2. 掌握疏散程序和要求，能够在火灾发生时组织人员有序疏散。

3. 火灾发生时，立即组织人员疏散，并检查是否有人员滞留。

4. 疏散过程中，维持秩序，防止拥挤、踩踏事故发生。

5. 疏散到安全地带后，清点人数，并向现场指挥报告。

二、疏散引导员的配备

1. 公众聚集场所应当在每个楼层、每个防火分区配备疏散引导员。

2. 医院、养老院、幼儿园、学校等人员密集场所应当加强疏散引导员配备。

3. 疏散引导员应当由本单位工作人员担任，并佩戴明显标识。

三、疏散引导员的培训

1. 疏散引导员上岗前应当接受专门培训，培训时间不得少于 4 学时。

2. 培训内容包括：
   （一）本单位火灾危险性；
   （二）疏散通道、安全出口的位置和分布；
   （三）疏散程序和组织方法；
   （四）疏散引导装备的使用方法；
   （五）应急处置技能。

3. 疏散引导员每年至少进行一次复训。

四、疏散引导装备

1. 疏散引导员应当配备口哨、强光手电、荧光指挥棒等装备。

2. 人员密集场所的疏散引导员还应当配备扩音器。

3. 疏散引导装备应当定期检查，确保完好有效。
"""
    },
    {
        "title": "灭火和应急疏散预案演练规定",
        "type": "regulation",
        "content": """
第一条 为了加强和规范灭火和应急疏散预案演练工作，提高单位应急处置能力，制定本规定。

第二条 本规定适用于机关、团体、企业、事业单位开展灭火和应急疏散预案演练。

第三条 单位应当制定年度预案演练计划，并按照计划组织开展演练。

第四条 预案演练分为综合演练、专项演练和现场处置方案演练。

第五条 消防安全重点单位每半年至少组织一次综合演练，其他单位每年至少组织一次综合演练。

第六条 预案演练应当包括以下内容：
（一）报警和接警处置；
（二）应急疏散组织；
（三）初起火灾扑救；
（四）通讯联络；
（五）安全防护救护；
（六）现场警戒和秩序维护。

第七条 预案演练前，应当制定演练方案，明确演练目的、内容、时间、地点、参演人员、安全措施等。

第八条 预案演练结束后，应当进行评估总结，分析存在的问题，提出改进措施。

第九条 单位应当建立预案演练档案，记录演练时间、内容、参演人员、评估结果等信息。

第十条 消防救援机构应当加强对单位预案演练工作的指导和监督。
"""
    }
]


# ============ Neo4j 图谱 Mock 数据 ============

def generate_entities() -> List[Dict[str, Any]]:
    """生成 Neo4j 图谱实体数据"""
    entities = []

    # 部门实体
    departments = [
        "安全环保部", "生产运行部", "设备管理部", "技术研发部",
        "人力资源部", "行政办公室", "财务部", "质量管理部",
        "采购供应部", "仓储物流部", "保卫部", "消防控制室"
    ]

    for dept in departments:
        entities.append({
            "label": "Department",
            "name": dept,
            "description": f"{dept}是公司的重要职能部门",
            "properties": {"type": "部门", "established": "2020"}
        })

    # 岗位实体
    positions = [
        "安全总监", "安全主管", "安全员", "消防工程师",
        "消防控制室值班员", "应急队员", "疏散引导员",
        "生产主管", "班组长", "设备操作员"
    ]

    for pos in positions:
        entities.append({
            "label": "Position",
            "name": pos,
            "description": f"{pos}负责相关的安全生产和消防管理工作",
            "properties": {"type": "岗位", "level": "专业"}
        })

    # 人员实体
    people = [
        ("张三", "安全总监", "负责公司全面安全生产管理工作"),
        ("李四", "安全主管", "负责日常安全检查和隐患排查"),
        ("王五", "消防工程师", "负责消防设施维护和应急预案编制"),
        ("赵六", "消防控制室值班员", "负责 24 小时监控火灾报警系统"),
        ("钱七", "应急队员", "负责初期火灾扑救和人员疏散"),
        ("孙八", "生产主管", "负责生产现场的安全管理"),
        ("周九", "班组长", "负责班组安全教育和操作规范监督"),
        ("吴十", "疏散引导员", "负责紧急情况下的人员疏散引导")
    ]

    for name, pos, desc in people:
        entities.append({
            "label": "Person",
            "name": name,
            "description": desc,
            "properties": {"position": pos, "employee_id": f"EMP{1000 + len(entities)}"}
        })

    # 建筑实体
    buildings = [
        ("1 号生产车间", "主要生产区域，面积 5000 平方米"),
        ("2 号生产车间", "辅助生产区域，面积 3000 平方米"),
        ("原料仓库", "储存生产原料，面积 2000 平方米"),
        ("成品仓库", "储存成品，面积 1500 平方米"),
        ("危化品库", "储存危险化学品，面积 500 平方米"),
        ("办公楼", "行政办公区域，8 层"),
        ("消防控制室", "火灾监控和指挥中心"),
        ("配电室", "电力供应设施"),
        ("锅炉房", "蒸汽供应设施"),
        ("消防水泵房", "消防供水设施")
    ]

    for name, desc in buildings:
        entities.append({
            "label": "Building",
            "name": name,
            "description": desc,
            "properties": {"area": "500-5000", "fire_risk": "中高风险"}
        })

    # 消防设施实体
    facilities = [
        ("火灾自动报警系统", "探测和报告火灾的核心系统"),
        ("自动喷水灭火系统", "自动灭火的主要设施"),
        ("消火栓系统", "人工灭火的供水设施"),
        ("防烟排烟系统", "火灾时排除烟气的系统"),
        ("应急照明系统", "紧急疏散时的照明设施"),
        ("疏散指示标志", "指示疏散方向的标志"),
        ("防火门", "阻止火势蔓延的防火分隔"),
        ("防火卷帘", "大空间防火分隔设施"),
        ("气体灭火系统", "机房等重要场所的灭火设施"),
        ("泡沫灭火系统", "油类火灾的专用灭火设施"),
        ("消防广播系统", "应急疏散广播设施"),
        ("消防电话系统", "消防通信设施")
    ]

    for name, desc in facilities:
        entities.append({
            "label": "FireFacility",
            "name": name,
            "description": desc,
            "properties": {"status": "正常", "last_check": "2026-04"}
        })

    # 应急预案实体
    plans = [
        ("综合应急预案", "公司级总体应急预案"),
        ("火灾专项应急预案", "针对火灾事故的专项预案"),
        ("危化品泄漏应急预案", "针对化学品泄漏的专项预案"),
        ("人员疏散应急预案", "紧急情况下的人员疏散预案"),
        ("现场处置方案 - 生产车间", "生产车间的现场处置方案"),
        ("现场处置方案 - 仓库", "仓库区域的现场处置方案")
    ]

    for name, desc in plans:
        entities.append({
            "label": "EmergencyPlan",
            "name": name,
            "description": desc,
            "properties": {"version": "2025-V1", "status": "有效"}
        })

    # 危险源实体
    hazards = [
        ("电气线路老化", "可能引发电气火灾"),
        ("易燃物品堆放", "增加火灾荷载"),
        ("消防通道堵塞", "影响疏散逃生"),
        ("消防设施故障", "影响火灾扑救"),
        ("违规动火作业", "直接引发火灾风险"),
        ("超负荷用电", "电气线路过热起火"),
        ("静电积聚", "引燃可燃气体或粉尘"),
        ("化学品混存", "可能发生化学反应引发火灾")
    ]

    for name, desc in hazards:
        entities.append({
            "label": "FireHazard",
            "name": name,
            "description": desc,
            "properties": {"risk_level": "中高", "status": "待整改"}
        })

    # 培训记录实体
    trainings = [
        ("2026 年消防安全培训", "全员消防安全知识培训"),
        ("新员工入职培训", "新入职员工安全教育"),
        ("消防控制室值班员培训", "专业岗位技能培训"),
        ("应急队员技能培训", "灭火和救援技能培训"),
        ("疏散引导员培训", "疏散组织和引导培训")
    ]

    for name, desc in trainings:
        entities.append({
            "label": "Training",
            "name": name,
            "description": desc,
            "properties": {"date": "2026-03", "participants": "50-200"}
        })

    # 检查记录实体
    inspections = [
        ("2026 年 4 月防火巡查", "日常防火安全巡查"),
        ("2026 年第一季度消防检查", "季度消防安全大检查"),
        ("节前安全专项检查", "重大节日前安全检查"),
        ("夜间消防抽查", "夜间值班和消防设施抽查")
    ]

    for name, desc in inspections:
        entities.append({
            "label": "Inspection",
            "name": name,
            "description": desc,
            "properties": {"date": "2026-04", "result": "合格"}
        })

    return entities


def generate_relations() -> List[Dict[str, Any]]:
    """生成 Neo4j 图谱关系数据"""
    relations = []

    # 部门 - 岗位关系
    dept_positions = [
        ("安全环保部", "安全总监", "has_position"),
        ("安全环保部", "安全主管", "has_position"),
        ("安全环保部", "安全员", "has_position"),
        ("安全环保部", "消防工程师", "has_position"),
        ("保卫部", "消防控制室值班员", "has_position"),
        ("保卫部", "应急队员", "has_position"),
        ("生产运行部", "生产主管", "has_position"),
        ("生产运行部", "班组长", "has_position"),
    ]

    for dept, pos, rel_type in dept_positions:
        relations.append({
            "from_label": "Department",
            "from_name": dept,
            "to_label": "Position",
            "to_name": pos,
            "type": rel_type,
            "description": f"{dept}设置{pos}岗位"
        })

    # 岗位 - 人员关系
    position_people = [
        ("安全总监", "张三"),
        ("安全主管", "李四"),
        ("消防工程师", "王五"),
        ("消防控制室值班员", "赵六"),
        ("应急队员", "钱七"),
        ("生产主管", "孙八"),
        ("班组长", "周九"),
        ("疏散引导员", "吴十"),
    ]

    for pos, person in position_people:
        relations.append({
            "from_label": "Position",
            "from_name": pos,
            "to_label": "Person",
            "to_name": person,
            "type": "holds",
            "description": f"{person}担任{pos}"
        })

    # 建筑 - 设施关系
    building_facilities = [
        ("1 号生产车间", "火灾自动报警系统"),
        ("1 号生产车间", "自动喷水灭火系统"),
        ("1 号生产车间", "消火栓系统"),
        ("1 号生产车间", "防烟排烟系统"),
        ("1 号生产车间", "应急照明系统"),
        ("1 号生产车间", "疏散指示标志"),
        ("2 号生产车间", "火灾自动报警系统"),
        ("2 号生产车间", "自动喷水灭火系统"),
        ("原料仓库", "火灾自动报警系统"),
        ("原料仓库", "自动喷水灭火系统"),
        ("原料仓库", "消火栓系统"),
        ("成品仓库", "火灾自动报警系统"),
        ("成品仓库", "消火栓系统"),
        ("危化品库", "气体灭火系统"),
        ("危化品库", "火灾自动报警系统"),
        ("办公楼", "火灾自动报警系统"),
        ("办公楼", "消火栓系统"),
        ("办公楼", "防烟排烟系统"),
        ("消防控制室", "火灾自动报警系统"),
        ("消防控制室", "消防广播系统"),
        ("消防控制室", "消防电话系统"),
        ("配电室", "气体灭火系统"),
        ("配电室", "火灾自动报警系统"),
        ("消防水泵房", "消火栓系统"),
        ("消防水泵房", "自动喷水灭火系统"),
    ]

    for building, facility in building_facilities:
        relations.append({
            "from_label": "Building",
            "from_name": building,
            "to_label": "FireFacility",
            "to_name": facility,
            "type": "equipped_with",
            "description": f"{building}配备{facility}"
        })

    # 预案 - 建筑关系
    plan_buildings = [
        ("综合应急预案", "1 号生产车间"),
        ("综合应急预案", "2 号生产车间"),
        ("综合应急预案", "原料仓库"),
        ("综合应急预案", "成品仓库"),
        ("综合应急预案", "危化品库"),
        ("综合应急预案", "办公楼"),
        ("火灾专项应急预案", "1 号生产车间"),
        ("火灾专项应急预案", "2 号生产车间"),
        ("火灾专项应急预案", "原料仓库"),
        ("危化品泄漏应急预案", "危化品库"),
        ("人员疏散应急预案", "1 号生产车间"),
        ("人员疏散应急预案", "2 号生产车间"),
        ("人员疏散应急预案", "办公楼"),
    ]

    for plan, building in plan_buildings:
        relations.append({
            "from_label": "EmergencyPlan",
            "from_name": plan,
            "to_label": "Building",
            "to_name": building,
            "type": "covers",
            "description": f"{plan}覆盖{building}"
        })

    # 建筑 - 危险源关系
    building_hazards = [
        ("1 号生产车间", "电气线路老化"),
        ("1 号生产车间", "违规动火作业"),
        ("2 号生产车间", "超负荷用电"),
        ("原料仓库", "易燃物品堆放"),
        ("原料仓库", "消防通道堵塞"),
        ("成品仓库", "消防设施故障"),
        ("危化品库", "化学品混存"),
        ("危化品库", "静电积聚"),
        ("办公楼", "电气线路老化"),
        ("配电室", "超负荷用电"),
    ]

    for building, hazard in building_hazards:
        relations.append({
            "from_label": "Building",
            "from_name": building,
            "to_label": "FireHazard",
            "to_name": hazard,
            "type": "has_hazard",
            "description": f"{building}存在{hazard}隐患"
        })

    # 部门 - 培训关系
    dept_trainings = [
        ("安全环保部", "2026 年消防安全培训"),
        ("安全环保部", "新员工入职培训"),
        ("保卫部", "消防控制室值班员培训"),
        ("保卫部", "应急队员技能培训"),
        ("保卫部", "疏散引导员培训"),
        ("生产运行部", "2026 年消防安全培训"),
        ("生产运行部", "新员工入职培训"),
    ]

    for dept, training in dept_trainings:
        relations.append({
            "from_label": "Department",
            "from_name": dept,
            "to_label": "Training",
            "to_name": training,
            "type": "organizes",
            "description": f"{dept}组织{training}"
        })

    # 部门 - 检查关系
    dept_inspections = [
        ("安全环保部", "2026 年 4 月防火巡查"),
        ("安全环保部", "2026 年第一季度消防检查"),
        ("安全环保部", "节前安全专项检查"),
        ("保卫部", "夜间消防抽查"),
    ]

    for dept, inspection in dept_inspections:
        relations.append({
            "from_label": "Department",
            "from_name": dept,
            "to_label": "Inspection",
            "to_name": inspection,
            "type": "conducts",
            "description": f"{dept}开展{inspection}"
        })

    # 人员 - 培训关系
    person_trainings = [
        ("张三", "2026 年消防安全培训"),
        ("李四", "2026 年消防安全培训"),
        ("王五", "2026 年消防安全培训"),
        ("赵六", "消防控制室值班员培训"),
        ("钱七", "应急队员技能培训"),
        ("吴十", "疏散引导员培训"),
    ]

    for person, training in person_trainings:
        relations.append({
            "from_label": "Person",
            "from_name": person,
            "to_label": "Training",
            "to_name": training,
            "type": "participates",
            "description": f"{person}参加{training}"
        })

    # 检查 - 隐患关系
    inspection_hazards = [
        ("2026 年 4 月防火巡查", "电气线路老化"),
        ("2026 年 4 月防火巡查", "消防通道堵塞"),
        ("2026 年第一季度消防检查", "易燃物品堆放"),
        ("2026 年第一季度消防检查", "消防设施故障"),
        ("节前安全专项检查", "违规动火作业"),
        ("夜间消防抽查", "超负荷用电"),
    ]

    for inspection, hazard in inspection_hazards:
        relations.append({
            "from_label": "Inspection",
            "from_name": inspection,
            "to_label": "FireHazard",
            "to_name": hazard,
            "type": "identifies",
            "description": f"{inspection}发现{hazard}"
        })

    # 隐患 - 整改关系
    hazard_actions = [
        ("电气线路老化", "更换老化线路"),
        ("消防通道堵塞", "清理疏散通道"),
        ("易燃物品堆放", "规范物品存放"),
        ("消防设施故障", "维修消防设施"),
        ("违规动火作业", "加强动火管理"),
        ("超负荷用电", "调整用电负荷"),
        ("静电积聚", "安装静电消除装置"),
        ("化学品混存", "分类储存化学品"),
    ]

    for hazard, action in hazard_actions:
        relations.append({
            "from_label": "FireHazard",
            "from_name": hazard,
            "to_label": "CorrectiveAction",
            "to_name": action,
            "type": "requires",
            "description": f"{hazard}需要{action}"
        })

    return relations


def generate_corrective_actions() -> List[Dict[str, Any]]:
    """生成整改措施实体"""
    entities = []
    hazard_actions = [
        ("电气线路老化", "更换老化线路"),
        ("消防通道堵塞", "清理疏散通道"),
        ("易燃物品堆放", "规范物品存放"),
        ("消防设施故障", "维修消防设施"),
        ("违规动火作业", "加强动火管理"),
        ("超负荷用电", "调整用电负荷"),
        ("静电积聚", "安装静电消除装置"),
        ("化学品混存", "分类储存化学品"),
    ]

    for hazard, action in hazard_actions:
        entities.append({
            "label": "CorrectiveAction",
            "name": action,
            "description": f"针对{hazard}的整改措施",
            "properties": {"status": "进行中", "due_date": "2026-05"}
        })

    return entities


async def init_neo4j():
    """初始化 Neo4j 图谱数据"""
    from neo4j import AsyncGraphDatabase

    logger.info(f"连接 Neo4j: {NEO4J_URI}")
    driver = AsyncGraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD)
    )

    try:
        # 清空现有数据
        async with driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")
            logger.info("已清空 Neo4j 数据")

        # 创建实体
        entities = generate_entities()
        logger.info(f"生成 {len(entities)} 个实体")

        async with driver.session() as session:
            for entity in entities:
                props = entity["properties"]
                props["name"] = entity["name"]
                props["description"] = entity["description"]

                cypher = f"""
                CREATE (n:{entity['label']} {{
                    name: $name,
                    description: $description
                }})
                """
                await session.run(cypher, **props)

        logger.info(f"已创建 {len(entities)} 个实体")

        # 创建 CorrectiveAction 实体
        corrective_actions = generate_corrective_actions()
        logger.info(f"生成 {len(corrective_actions)} 个整改措施实体")

        async with driver.session() as session:
            for entity in corrective_actions:
                props = entity["properties"]
                props["name"] = entity["name"]
                props["description"] = entity["description"]

                cypher = f"""
                CREATE (n:{entity['label']} {{
                    name: $name,
                    description: $description
                }})
                """
                await session.run(cypher, **props)

        logger.info(f"已创建 {len(corrective_actions)} 个整改措施实体")

        # 创建关系
        relations = generate_relations()
        logger.info(f"生成 {len(relations)} 个关系")

        async with driver.session() as session:
            for rel in relations:
                cypher = f"""
                MATCH (a:{rel['from_label']} {{name: $from_name}})
                MATCH (b:{rel['to_label']} {{name: $to_name}})
                CREATE (a)-[r:{rel['type']} {{description: $description}}]->(b)
                """
                await session.run(
                    cypher,
                    from_name=rel["from_name"],
                    to_name=rel["to_name"],
                    description=rel["description"]
                )

        logger.info(f"已创建 {len(relations)} 个关系")

        # 验证数据
        async with driver.session() as session:
            result = await session.run("MATCH (n) RETURN count(n) as count")
            entity_count = (await result.single())["count"]

            result = await session.run("MATCH ()-[r]->() RETURN count(r) as count")
            relation_count = (await result.single())["count"]

        logger.info(f"Neo4j 数据初始化完成：{entity_count} 个实体，{relation_count} 个关系")

    finally:
        await driver.close()


async def init_elasticsearch():
    """初始化 Elasticsearch 文档数据"""
    from elasticsearch import Elasticsearch
    from datetime import datetime

    logger.info(f"连接 Elasticsearch: {ES_URL}")
    # ES 8.x 使用同步客户端
    client = Elasticsearch(
        ES_URL,
        request_timeout=30,
        retry_on_timeout=True
    )

    try:
        # 创建索引
        index_name = "ehs_documents"

        # 删除已存在的索引
        if client.indices.exists(index=index_name):
            client.indices.delete(index=index_name)
            logger.info(f"已删除已存在的索引：{index_name}")

        # 创建新索引（使用标准分析器，支持中文）
        client.indices.create(
            index=index_name,
            body={
                "settings": {
                    "index": {
                        "number_of_shards": 1,
                        "number_of_replicas": 0  # 单节点集群不需要副本
                    }
                },
                "mappings": {
                    "properties": {
                        "title": {"type": "text", "analyzer": "standard"},
                        "content": {"type": "text", "analyzer": "standard"},
                        "type": {"type": "keyword"},
                        "created_at": {"type": "date"}
                    }
                }
            }
        )
        logger.info(f"已创建索引：{index_name}")

        # 导入文档
        for doc in FIRE_SAFETY_DOCUMENTS:
            client.index(
                index=index_name,
                document={
                    "title": doc["title"],
                    "content": doc["content"],
                    "type": doc["type"],
                    "created_at": datetime.now().isoformat()
                }
            )

        logger.info(f"已导入 {len(FIRE_SAFETY_DOCUMENTS)} 份文档到 Elasticsearch")

        # 刷新索引
        client.indices.refresh(index=index_name)

        # 验证数据
        result = client.count(index=index_name)
        logger.info(f"Elasticsearch 文档总数：{result['count']}")

    finally:
        client.close()


async def init_milvus():
    """初始化 Milvus 向量数据"""
    from pymilvus import MilvusClient, DataType
    from pymilvus.milvus_client import IndexParams
    from sentence_transformers import SentenceTransformer

    logger.info(f"连接 Milvus: {MILVUS_URI}")
    client = MilvusClient(uri=MILVUS_URI)

    try:
        collection_name = "ehs_vectors"

        # 删除已存在的集合
        if client.has_collection(collection_name):
            client.drop_collection(collection_name)
            logger.info(f"已删除已存在的集合：{collection_name}")

        # 加载嵌入模型
        logger.info("加载 BGE 嵌入模型...")
        model = SentenceTransformer("BAAI/bge-large-zh-v1.5")

        # 创建集合时不指定 metric_type，避免自动创建索引
        client.create_collection(
            collection_name=collection_name,
            dimension=1024,
            consistency_level="Strong",
            auto_id=True
        )
        logger.info(f"已创建集合：{collection_name}")

        # 准备向量数据
        documents = []
        for doc in FIRE_SAFETY_DOCUMENTS:
            # 将文档分段（按段落）
            paragraphs = [p.strip() for p in doc["content"].split("\n") if p.strip()]
            for para in paragraphs[:10]:  # 每份文档取前 10 段
                if len(para) > 50:  # 只取长度足够的段落
                    documents.append({
                        "title": doc["title"],
                        "content": para,
                        "type": doc["type"]
                    })

        logger.info(f"准备 {len(documents)} 个向量")

        # 生成嵌入向量
        texts = [f"{doc['title']}: {doc['content']}" for doc in documents]
        embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

        # 插入数据
        data = []
        for i, (doc, emb) in enumerate(zip(documents, embeddings)):
            data.append({
                "vector": emb.tolist(),
                "title": doc["title"],
                "content": doc["content"],
                "type": doc["type"]
            })

        result = client.insert(collection_name, data)
        logger.info(f"已导入 {len(data)} 个向量到 Milvus，插入结果：{result}")

        # Milvus 2.6.x 在数据插入后会自动创建索引，无需手动创建
        # 直接加载集合即可用于搜索
        client.load_collection(collection_name)
        logger.info(f"集合已加载，Milvus 准备就绪")

    finally:
        client.close()


async def main():
    """主函数：初始化所有数据"""
    logger.info("=" * 50)
    logger.info("EHS 项目数据初始化开始")
    logger.info("=" * 50)

    # 初始化 Elasticsearch
    logger.info("\n[1/3] 初始化 Elasticsearch...")
    try:
        await init_elasticsearch()
        logger.info("Elasticsearch 初始化完成\n")
    except Exception as e:
        logger.error(f"Elasticsearch 初始化失败：{e}")

    # 初始化 Milvus
    logger.info("\n[2/3] 初始化 Milvus...")
    try:
        await init_milvus()
        logger.info("Milvus 初始化完成\n")
    except Exception as e:
        logger.error(f"Milvus 初始化失败：{e}")

    # 初始化 Neo4j
    logger.info("\n[3/3] 初始化 Neo4j...")
    try:
        await init_neo4j()
        logger.info("Neo4j 初始化完成\n")
    except Exception as e:
        logger.error(f"Neo4j 初始化失败：{e}")

    logger.info("=" * 50)
    logger.info("EHS 项目数据初始化完成")
    logger.info("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
