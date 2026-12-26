/**
 * 辽东学院样例的图画法。只记账，不出图，不按校切换。
 * 口令「做校规包」再决定哪些图显示、哪些画法接到现有图上。
 * 对照：信息学院 B2106《智慧养老》论文（用户给出的 docx）。
 * 下面每条都按那篇图面，不按教材理想 UML。
 */

export const LIAODONG_DIAGRAM_STYLE = [
  {
    id: 'actors',
    title: '参与者图',
    group: 'analysis',
    placeholder: true,
    draw: '只横排火柴人，下面写角色名。不画系统框，也不画椭圆。',
  },
  {
    id: 'usecases',
    title: '用例图',
    group: 'analysis',
    placeholder: false,
    draw: '先单独横排火柴人，标角色名。总图一个系统框：角色在框外，椭圆在框内，角色到用例用实线。用例之间用虚线，线上写 «include»。全系统一张，不按角色拆多张。',
  },
  {
    id: 'usecase-doc',
    title: '用例文档',
    group: 'analysis',
    placeholder: true,
    draw: '左右两列。左列依次是：用例名称、用例编号、参与者、用例描述、触发器、前置条件、后置条件、基本事件流、扩展事件流、结论、数据需求。一个主要用法一张表。',
  },
  {
    id: 'classes-actors',
    title: '参与者类',
    group: 'design',
    placeholder: true,
    draw: '火柴人，名字加下划线。下面只列属性，每行「- 名字: 类型」，没有方法栏。四个角色横排一张。',
  },
  {
    id: 'classes',
    title: '业务实体类',
    group: 'design',
    placeholder: false,
    draw: '三栏矩形。类名写成「英文(中文类)」。属性前加 -，方法前加 +，方法带空括号。关系图用同一批类框，连线上只标 1 或 1..*，不写动词。',
  },
  {
    id: 'object',
    title: '对象图',
    group: 'design',
    placeholder: true,
    draw: '两格矩形。上格「:类名」加下划线，下格写「属性 = 取值」。实例之间用直线。一个用法一张，例如老人添加运动。',
  },
  {
    id: 'package',
    title: '包图',
    group: 'design',
    placeholder: true,
    draw: '文件夹形的包，包里列类，类前带小图标。包与包用虚线箭头，线上写 «import»，多指向中间的参与者包。全系统一张。',
  },
  {
    id: 'sequences',
    title: '顺序图',
    group: 'design',
    placeholder: false,
    draw: '从左到右：角色火柴人、界面、控制类、数据库。生命线用虚线，上面有激活条。请求是实线，消息写成「中文()」；返回是虚线。一个用法一张，和通信图讲同一件事。',
  },
  {
    id: 'communication',
    title: '通信图',
    group: 'design',
    placeholder: true,
    draw: '和对应顺序图同一件事。对象横排成矩形，不用生命线。实线箭头，序号写在消息前：去程 0.1、0.2、0.3，回程从大号往回，如 0.4、0.5、0.6。',
  },
  {
    id: 'state',
    title: '状态机图',
    group: 'design',
    placeholder: true,
    draw: '实心圆标「开始」，双圆标「结束」。状态是圆角矩形。判断是菱形，是/否、通过/不通过写在箭头上。不画泳道。一个用法一张。',
  },
  {
    id: 'activities',
    title: '活动图',
    group: 'design',
    placeholder: false,
    draw: '泳道按参与的角色再加一列「系统」，两列或三列都有。实心圆开始，双圆结束。动作是圆角矩形。判断用菱形，字写在箭头上。同时做的两步用上下两条粗同步条夹住。',
  },
  {
    id: 'component',
    title: '组件图',
    group: 'design',
    placeholder: true,
    draw: '组件是带小图标的矩形。依赖用虚线箭头。对外接口画成小圆，旁边写接口名，例如「订单信息」「投诉信息」。按一条业务链画一张。',
  },
  {
    id: 'deployment',
    title: '部署图',
    group: 'design',
    placeholder: true,
    draw: '全系统只一张。三个立体节点从左到右：客户端、服务器端、数据库服务器端。连线上标 «HTTP»、«DAO»。',
  },
  {
    id: 'er-attr',
    title: '实体属性图',
    group: 'design',
    placeholder: false,
    draw: '中间一个矩形写实体中文名，属性是椭圆，直线连到矩形。只写中文属性名，不画外键。一个实体一张。',
  },
  {
    id: 'er',
    title: 'E-R 图',
    group: 'design',
    placeholder: false,
    draw: '矩形是实体，菱形是动词（生成、包含、管理）。线上标 1 或 n。总图不画属性椭圆，属性留在实体属性图。全系统一张。',
  },
]

function toPlaceholderCard(item) {
  return {
    id: item.id,
    title: item.title,
    desc: item.draw,
    action: '未出',
    placeholder: true,
    loading: false,
    open() {},
  }
}

export function liaodongPlaceholderCards(group) {
  return LIAODONG_DIAGRAM_STYLE
    .filter((item) => item.placeholder && item.group === group)
    .map(toPlaceholderCard)
}

/** 手调名单里的占位。点不开，不读材料。 */
export function liaodongOverrideSlots() {
  return LIAODONG_DIAGRAM_STYLE.filter((item) => item.placeholder).map((item) => ({
    id: item.id,
    label: item.title,
    placeholder: true,
    draw: item.draw,
  }))
}
