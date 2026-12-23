# 星潮 · 精灵训练场

这是一个用 Python、Textual 和 Rich 编写的中文终端游戏。玩家与电脑各带三只精灵，每回合各派一只在场上行动。整个游戏在本地单进程运行，比赛状态保存在内存中，退出后再次启动会开新局。

## 运行游戏

本机项目目录为 `D:\Codex-Work\TUI`。双击 [play.cmd](play.cmd) 即可启动游戏。脚本会先检查项目自己的 `.venv`，迁移到新电脑后如果环境缺失或路径失效，脚本会自动重新创建并安装依赖。

```powershell
.\play.cmd
```

脚本会切换到自身所在目录，再用 `.venv\Scripts\python.exe` 运行 `main.py`。创建虚拟环境时优先使用 Windows 的 `py -3`，找不到时使用系统 `python`。如果启动后窗口闪退，可在 PowerShell 中直接执行 `.\.venv\Scripts\python.exe .\main.py` 查看报错。

### 新电脑或需要重建环境时

本机已用 Python 3.14.7 验证，[requirements.txt](requirements.txt) 固定 Textual 8.2.8。安装依赖时会一并安装 Rich。通常不需要手动执行下面的命令，双击 `play.cmd` 会自动完成这些步骤。

```powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
.\play.cmd
```

复制项目时，保留源码、数据、脚本、依赖文件和文档。`.venv` 不需要复制，目标机器会由 `play.cmd` 重新创建。`__pycache__` 是 Python 自动生成的缓存。

### 窗口与按键

启动后进入主菜单。用方向键选择、回车确认，也可以直接点击按钮。默认选中「测试战斗界面」，按回车即可试玩。「开始游戏」「载入游戏」「设置」目前显示暂未开放提示。「退出」关闭程序。

建议用 Windows Terminal 最大化试玩。战斗画布固定为 **160 列 × 45 行**。窗口过小时会显示当前尺寸，可按 `M` 返回主菜单，或最大化窗口、按 `Ctrl` + `-` 缩小字号后继续当前对局。

| 按键 | 操作 |
| --- | --- |
| `1` | 战斗。用方向键在左侧大招和四个普通技能之间移动 |
| `2` | 道具。体力药剂直接作用于出战精灵，PP 药剂还要选择一个技能 |
| `3` | 精灵。选择后备精灵主动换入，或在出战精灵倒下后补位 |
| `4` | 撤退。默认选择继续战斗，需移到确认撤退再按回车 |
| `←` / `→` 或 `↑` / `↓` | 在当前栏目循环选择 |
| `Enter` | 确认当前动作 |
| `Tab` | 短按切换详情弹窗。Windows 下长按查看、松开收起，查看时仍可切换选项 |
| `F` | 查看魂印详情，左右切换双方，再按 F 或 Esc 关闭 |
| `S` | 查看状态详情，左右切换双方，再按 S 或 Esc 关闭 |
| `T` | 战报按回合顺序排列，打开时定位到最下方的最新记录。向上滚动查看旧回合，PgUp / PgDn 翻页，再按 T 或 Esc 关闭 |
| `Esc` | 优先关闭弹窗。选择 PP 恢复目标时返回道具栏，其他常规菜单返回战斗 |
| `M` | 返回主菜单。再次进入「测试战斗界面」继续当前对局 |
| `R` / `Ctrl+Q` | 对局结束后按 R 再来一场，Ctrl+Q 退出程序 |

### 鼠标操作

在支持鼠标事件的终端中，键盘和鼠标可以交替使用。

- 左键点击右下角菜单切换栏目。悬停卡片查看详情，左键单击即确认。使用 PP 药剂后，再点击需要恢复的技能。
- 头像框查看魂印，头像下方的「≡ 状态」和血条下的状态标记查看状态详情。悬停临时查看，点击固定，右键关闭。精灵菜单的卡片详情也会显示魂印。
- 点击战报文字区或底部的「T 战报」查看历史。将指针移到弹窗内滚动滚轮，右键返回。比赛结束后可点击「再来一场」。
- `Arena.draw` 和 `Arena.controls` 按画布坐标登记点击区域。`mouse_target` 扣除居中偏移，`on_click` 与键盘共用 `handle_input`。调整布局时同步检查点击区域。

## 项目文件与职责

| 文件 | 作用 | 修改入口 |
| --- | --- | --- |
| [play.cmd](play.cmd) | Windows 启动脚本 | 工作目录、Python 路径 |
| [preview_types.cmd](preview_types.cmd) | 独立属性预览 | 启动 [preview_types.py](preview_types.py)，方向键查看技能卡示例，Esc 退出 |
| [requirements.txt](requirements.txt) | 安装依赖 | Textual 版本 |
| [main.py](main.py) | 终端界面和输入控制 | `Arena`、`DetailPopup`、卡片与血条绘制函数 |
| [title_screen.py](title_screen.py) | 主菜单 | `TitleScreen` 负责标题、按钮导航和入口分发 |
| [battle/__init__.py](battle/__init__.py) | 对外接口 | 保持 `from battle import Battle, Pet` 等导入方式 |
| [engine.py](battle/engine.py) | 对局生命周期 | `Battle.prepare` 登场与回合开始、`play` 行动、`settle` 胜负与继承 |
| [phases.py](battle/phases.py) | 触发顺序 | `ACTION_PHASES`、`Exchange.emit`、`check_defeats` |
| [action.py](battle/action.py) / [events.py](battle/events.py) | 单次行动和战报 | `Action` 保存命中、行动顺位和实际伤害，`Event` 保存回合、节点、阵营和消息 |
| [pet.py](battle/pet.py) / [data.py](battle/data.py) | 精灵实例与数据加载 | `Pet`、`load_table` |
| [damage.py](battle/damage.py) / [effects.py](battle/effects.py) | 扣血和效果 | 普通伤害、固定伤害、恢复和能力等级等 |
| [status.py](battle/status.py) / [soul_mark.py](battle/soul_mark.py) | 持续状态和触发规则 | 计时、继承、读取触发配置 |
| [sprites.py](sprites.py) | 终端精灵像素图 | `pipi_sprite` 合并上下两行像素，`main.py` 的 `fighter_line` 负责显示 |
| [data/species.json](data/species.json) | 精灵模板 | 名称、属性、种族值、抗性、魂印和五个技能 ID |
| [data/moves.json](data/moves.json) | 技能模板 | 属性、类别、威力、次数、先制和效果 |
| [data/types.json](data/types.json) | 属性克制表 | 攻击属性到防守属性的倍率 |
| [data/type_styles.json](data/type_styles.json) | 属性显示配置 | 战斗与预览共用的图标和颜色 |
| [data/items.json](data/items.json) | 药剂模板 | 名称、每局初始数量和恢复量 |

## 整体架构与调用流程

`main.py` 导入 `battle` 包。引擎可以独立运行，界面从引擎读取状态，另外直接读取 `ITEMS` 和 `TYPES` 绘制道具与倍率。

```text
play.cmd → main.py → Arena().run()
                     ├─ compose / on_mount  创建画布、弹窗和尺寸提示
                     ├─ restart             创建 Battle 和菜单初始状态
                     ├─ show_title          压入 TitleScreen，选择测试战斗后弹出该页面
                     └─ handle_input        处理按键和鼠标点击
                        ├─ change / 方向键  切换菜单或移动光标
                        ├─ Tab              切换详情
                        └─ confirm          将当前选择转换为动作
                           └─ Battle.play   校验动作、选择电脑技能、结算回合
                              └─ Exchange.execute / emit  执行步骤并分发效果
                     ↓
                Arena.draw → 读取当前状态，重绘战场、底栏和弹窗
```

**状态归属**

- `Arena` 保存界面状态。`menu` 是从 0 开始的菜单编号，`positions` 记录各栏光标，`targeting` 表示正在为 PP 药剂选择目标，`details` 控制弹窗，`notice` 显示操作提示。
- `Battle` 保存整场比赛。`team` 保留我方全部成员，`active` 指向出战成员。`rivals` 按出场顺序排列，`enemy` 取队首。`stock`、`turn`、`result`、`log` 分别记录库存、回合、结果和近期战报。
- `Pet` 引用共享的精灵与技能模板，每个实例独立保存 `hp`、`pp` 列表和 `shield`。调整当前血量或剩余次数时操作实例字段，直接修改共享模板会影响其他同种精灵。

### 引擎接口

`Battle.play(action, slot=0)` 直接更新当前对象。成功返回 `None`，操作受限时返回中文提示，由 `Arena.confirm` 显示。未知动作会触发 `ValueError`。调用方负责传入有效的零基索引。

| action | slot 含义 | 结算方式 |
| --- | --- | --- |
| `move` | 精灵技能列表中的索引 0～4 | 双方按先制和速度行动 |
| `hp` | 忽略 | 恢复当前精灵体力，随后对方出招 |
| `pp` | 要恢复的技能索引 0～4 | 恢复指定技能的 PP，随后对方出招 |
| `switch` | 我方队伍索引 | 主动换入者承受本回合攻击。倒下补位免费，对方不会额外攻击 |
| `retreat` | 忽略 | 将比赛结果设为已撤退 |

电脑从剩余 PP 大于零的技能中随机选招。双方攻击时，先比较 `priority`，再比较 `speed`，两者相同则我方先动。行动前已倒下的精灵跳过出招。所有技能耗尽时使用 `STRUGGLE`。电脑精灵倒下后自动替补，我方倒下后由玩家选择替补。

每只精灵的 `Pet.stages` 独立保存物攻、特攻、物防、特防、速度和命中等级。皮皮的「提升」消耗 1 PP，六项各升一级，最高 +6，换下、倒下或重开清零。血条下方显示非零等级。前五项通过 `Pet.effective` 按战斗数值 × (2 + 等级) / 2 计算，命中通过 `Pet.accuracy` 按技能基础命中率 × (3 + 等级) / 3 计算，最高 100%。技能的 `accuracy` 缺省为 100，未命中仍消耗 PP。

### 战斗阶段与扩展方法

1. 首发和换入执行 `on_enter`。每回合选招前执行一次 `turn_start`。主动换人占用行动，倒下补位免费。
2. 选招后锁定双方行动顺序。双方在同一节点触发时先比较先制，再比较当前有效速度，同分我方优先。登场和回合开始尚未选招，先制按 0 处理。同一精灵依次执行技能、持续技能效果、异常状态、魂印。同来源按配置顺序执行。
3. 出招按 [ACTION_PHASES](battle/phases.py) 顺序执行。行动前检查控制，释放时扣 PP，命中后执行 `on_hit`。攻击再经过伤害前、主伤害、`after_attack_hit` 和目标的 `after_hit_taken`，最后执行 `after_skill` 和 `after_action`。未命中跳过命中和伤害相关节点。
4. 每个节点先收集触发队列，再执行并检查倒下。目标体力归零后跳过作用于它的后续效果，存活者的自身效果仍可执行。单方倒下时先结算击杀者 `on_kill`，再结算倒下者 `on_defeat`。同一节点双方倒下直接平局，即使还有后备。不同节点先后倒下按剩余队伍判定。
5. `turn_end` 先触发效果再扣持续回合。先手施加的 3 回合效果当回合结束剩 2，后手施加的仍剩 3，下一回合开始计时。晶壁只覆盖当回合。离场清除能力等级、异常、持续效果和盾。击杀技能可配置 `"inherit_on_ko": ["negative_stages", "ailments"]`，使被击杀方的下一只精灵继承能力下降和异常。只需要其中一项时保留对应键即可。

在 `ACTION_PHASES` 插入一个三元组即可扩展出招步骤。例如在主伤害前增加 `("check_barrier", attack_hit, check_barrier)`。第二项是执行条件，返回假只跳过此节点。第三项接收 `(exchange, action)`，返回假则中断这次行动。只分发触发器时第三项填 `None`。新效果的执行逻辑放入 `effects.resolve_effect`。

技能、魂印和持续状态都可以配置 `triggers`。例如皮皮的灵羽在攻击技能命中、主伤害结算后触发一次。固定伤害按百分数抗性折算，抗性 20 时 10 点变为 8 点，可击杀。固定伤害本身不会再次触发攻击命中。

```json
{
  "name": "灵羽",
  "triggers": [
    {"phase": "after_attack_hit", "effect": "fixed_damage", "target": "enemy", "value": 10}
  ]
}
```

持续效果示例可放在技能的 `triggers` 数组里。目标相对于效果拥有者，`self` 指自身，`enemy` 指对方。同名状态刷新持续时间。`ailment` 表示异常，支持 `blocks_action` 限制行动。

```json
{
  "phase": "on_hit", "effect": "status", "target": "self",
  "status": {
    "name": "回春", "icon": "+", "description": "每回合结束回复 5 点体力", "turns": 3,
    "triggers": [{"phase": "turn_end", "effect": "heal", "target": "self", "value": 5}]
  }
}
```

### 伤害计算

`damage.attack_damage` 按以下公式计算普通攻击伤害。

```text
基础伤害 = 威力 × 0.48 × 攻击数值 ÷ 防御数值 × 属性倍率
实际扣血 = min(目标当前 HP, max(1, round(基础伤害 × 护盾系数)))
```

物攻使用 `attack / defense`，特攻使用 `sp_attack / sp_defense`。晶壁生效时护盾系数为 0.25，平时为 1。汲取回复实际扣血的一半，向下取整，最多回到满血。

`Battle.history` 按回合编号保存本场行动，回合内按实际执行顺序排列。`Battle.log` 指向最近一回合的记录，倒下补位追加到该回合。主界面显示最近三行，`battle_report` 展示完整历史。重开或退出后清空。

## 数据修改指南

配置文件使用 UTF-8。`battle/data.py` 在导入时从项目根目录下的 `data` 加载数据。**修改 JSON 后退出并重新启动游戏**，按 R 只会依照内存中的模板创建新局。

### 调整大招或添加精灵

以潮鳍兽为例，在 `species.json` 里找到 `tide`，其技能列表是 `["wave", "rush", "guard", "drain", "ocean"]`。在 `moves.json` 中找到 `ocean`，修改 `power` 可以调整沧海奔涌的威力，修改 `pp` 可以调整每局可用次数。引用同一技能 ID 的精灵会共享这项配置。

**技能列表按普通技能 1～4、大招的顺序存储。** 界面用 `SLOTS = (4, 0, 1, 2, 3)` 将大招移到最左端。出招、详情和 PP 恢复目标都按此映射取值。

| 界面从左到右 | 大招 | 普通 1 | 普通 2 | 普通 3 | 普通 4 |
| --- | --- | --- | --- | --- | --- |
| 光标索引 | 0 | 1 | 2 | 3 | 4 |
| 数据索引 | 4 | 0 | 1 | 2 | 3 |
| 潮鳍兽技能 ID | ocean | wave | rush | guard | drain |

新增精灵时，复制一条模板并使用唯一 ID，填写 `name`、`type`、`moves` 和下表中的字段。两项防御应大于零，五个技能 ID 均须存在。最后在 `Battle.__init__` 中将新 ID 编入 `team` 或 `rivals` 的初始阵容。

| 模板字段 | 含义与默认值 |
| --- | --- |
| `base_stats` | 物攻 `attack`、特攻 `sp_attack`、物防 `defense`、特防 `sp_defense`、速度 `speed`、体力 `hp`。旧模板仍可将六项写在顶层 |
| `resistances.damage` | 致命伤害 `critical`、固定伤害 `fixed`、百分比伤害 `percentage`，缺省值均为 0 |
| `resistances.status` | 按异常状态 ID 保存各自抗性值，默认空对象 |
| `soul_mark` | 默认 `null`。配置魂印时填写名称 `name`、说明 `description` 和触发规则列表 `triggers`。规则格式见上文灵羽示例 |

`Pet.base_stats` 保存种族值，`Pet.stats` 是独立的战斗数值副本，当前按种族值直接初始化。`Pet.hp` 记录剩余体力。固定伤害抗性已生效，致命伤害、百分比伤害和异常抗性仍是预留字段。

### 其他常见改动

| 想修改的内容 | 需要同步检查的位置 |
| --- | --- |
| 增加伤害技能 | 在 `moves.json` 填写 `name`、`type`、`kind`、`power`、`pp`，可选 `priority` 默认为 0。把 ID 放入精灵的 `moves` |
| 增加技能特效规则 | 旧技能的 `effect` 支持 `shield`、`drain` 和 `boost_all`。新效果使用 `triggers`，并同步更新 `main.py` 的 `skill_details` |
| 调整克制关系 | `types.json` 外层是攻击属性，内层是防守属性。水行火列为 1.5，反向单独配置。已有攻击属性下缺少的防守项默认倍率为 1 |
| 新增属性 | 添加 `types.json` 外层条目及相关倍率，在 `type_styles.json` 为同名属性填写 `icon` 和 `color`。预览按 `types.json` 的顺序排列 |
| 调整药剂 | `items.json` 中 `count` 管每局库存，`amount` 管恢复量。新增药剂还需更新 `Arena.entries`、`description`、`on_key`、`confirm` 和 `Battle.play`，当前菜单按 hp、pp 两项处理 |
| 改电脑决策 | 在 `Battle.play` 中查找 `random.choice(options)`，保留全部 PP 耗尽时的处理 |

## 界面与交互

`Arena.compose` 创建固定画布，`Arena.draw` 根据对局状态更新主界面。菜单选项由 `Arena.entries` 提供，`Arena.controls` 负责绘制。查看详情时，`Arena.description` 生成内容，`DetailPopup.show_at` 在独立图层显示弹窗。

双方精灵的属性决定顶部的双向倍率。技能提示和实际伤害使用所选技能的属性。例如，水系精灵对火系精灵的属性倍率为 ×1.5，使用普通系技能时按 ×1 结算。

## 修改后的验证

在项目根目录用 PowerShell 执行以下命令，可以检查依赖、Python 语法和开局数据。

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m py_compile main.py battle\engine.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -X utf8 -c "from battle import Battle; b = Battle(); print(b.active.name, b.enemy.name, b.active.pp)"
```

当前开局应输出 `皮皮 焰尾狐 [10, 35, 30, 35, 3]`。开局按 Enter 使用「提升」，检查六项 +1 和第五技能命中从 85% 升至 100%。调整过阵容或技能后，按新配置核对结果。

启动 `.\play.cmd` 后按回车进入测试战斗。按 M 返回主菜单，再点击「测试战斗界面」，确认回合数和体力与返回前一致。

1. 缩小窗口至画布放不下，再放大窗口。确认恢复后可继续原对局。
2. 开局按左键选中大招，按 Tab 查看详情，切换技能后确认弹窗跟随光标。检查短按切换与长按松开。
3. 使用一次大招，按 `2`、`→`、`Enter` 进入 PP 目标选择。先按 Esc 取消，核对库存。再操作一次并选中大招，确认只恢复该技能且只消耗一瓶药剂。
4. 按 `3` 换入后备精灵，检查血条、双向倍率与技能栏。精灵倒下后补位，核对回合数与战报。
5. 按 `4` 检查默认选项，确认撤退后按 R 重开，核对体力、PP、库存和回合数。

自动化检查可用 Textual 的 `Arena.run_test(size=(160, 45))` 配合 `pilot.press` 和 `pilot.resize_terminal` 模拟操作。涉及随机出招的规则测试可在测试中固定电脑选招，以便复现同一回合。

## 文档维护约定

当项目架构、启动方式、数据格式、战斗规则或核心操作流程有重要变化时，更新对应章节。日常视觉微调以源码为准。
