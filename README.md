# aesthetic-director

让编程助手在写界面前先确定布局和视觉规则，完成后检查真实截图。适用于新页面、组件、弹窗、表单和现有界面改版。

## 安装

将整个仓库放入助手的技能目录，保留文件之间的相对位置。Pi 可使用用户技能目录：

~~~bash
git clone https://github.com/ani13-teach/aesthetic-director.git ~/.agents/skills/aesthetic-director
~~~

Windows PowerShell：

~~~powershell
git clone https://github.com/ani13-teach/aesthetic-director.git "$HOME/.agents/skills/aesthetic-director"
~~~

在 Pi 中运行 `/reload`，或重新启动会话。其他助手需支持读取 `SKILL.md` 和本地文件。

## 使用

在项目目录中提出界面需求，例如：

~~~text
/skill:aesthetic-director 给设置页增加供应商列表，沿用现有组件，完成后检查桌面和窄窗口截图。
~~~

流程分为三步：

1. 确认主要任务、信息顺序、布局、风格和页面状态。
2. 复用项目已有组件与样式规则，实现功能。
3. 查看真实画面，检查操作、溢出、对齐和键盘焦点，再修正发现的问题。

只改错别字、单个颜色或间距时，沿用现有规范即可。

## 可选工具

技能本身没有强制依赖。随附脚本使用 Python 3.10 及以上版本；截图脚本还需要本机 Chrome 或 Edge。

~~~bash
python scripts/contrast.py '#667085' '#FFFFFF'
python scripts/screenshot.py http://localhost:5173 --sizes 1440x900 390x844 --out ui-shots
~~~

截图使用独立浏览器配置，不带登录状态；需要登录或交互时，使用项目已有的浏览器测试工具。

## 文件

- [SKILL.md](SKILL.md)：完整流程与检查要求。
- [设计契约](references/DESIGN_BRIEF.md)：页面目标、结构和组件规划。
- [视觉检查](references/VISUAL_PRINCIPLES.md)：层级、密度、排版与颜色。
- [界面模式](references/UI_PATTERNS.md)：表单、后台、工具和展示页面。
- [截图审查](references/REVIEW_TEMPLATE.md)：检查记录格式。
- [协作交接](references/AGENT_HANDOFF.md)：向其他代理传递设计规则。

## 许可证

[MIT](LICENSE)，Copyright (c) 2026 ani13-teach。
