# 飞书极简表格嵌图 PRD（XML）发布、末章默认折叠与 Jira 一句话同步手册

本手册沉淀经过线上批量实测验证的飞书云文档（`lark-cli` v2 XML）黄金排版参数、原生画板语法、末章 `folded: true` 原生折叠接口与 Jira 极简卡片联动规范。

---

## 一、飞书 XML 黄金列宽与排版契约

飞书正文阅读区标准总宽建议控制在 **`780px`**，三张核心表格统一按以下列宽与表头底色配置，保证电脑端与手机飞书打开均不挤压折行：

1. **主表 `<h1>需求说明</h1>`（三列嵌图，`128 + 362 + 290 = 780`）**：
   ```xml
   <table>
     <colgroup><col width="128"/><col width="362"/><col width="290"/></colgroup>
     <thead>
       <tr>
         <th background-color="light-gray" vertical-align="top"><p><b>模块</b></p></th>
         <th background-color="light-gray" vertical-align="top"><p><b>需求说明</b></p></th>
         <th background-color="light-gray" vertical-align="top"><p><b>原型&amp;设计稿</b></p></th>
       </tr>
     </thead>
     <tbody>
       <tr>
         <td vertical-align="top"><p><b>模块名称</b></p></td>
         <td vertical-align="top">
           <ol>
             <li><b>卡片结构 / 模块内容</b><ul><li>短句规则 1</li><li>短句规则 2</li></ul></li>
             <li><b>交互规则 / 边界防呆</b><ul><li>点击与异常防呆规则</li></ul></li>
           </ol>
         </td>
         <td vertical-align="top">
           <img path="@./imgs/module_1_2x.png" caption="四态/单屏直观图注"/>
         </td>
       </tr>
     </tbody>
   </table>
   ```
   - **铁律**：所有 `<img .../>` 必须放在第 3 列 `<td vertical-align="top">...</td>` 内，路径以 `@./` 相对于 XML 所在目录解析。

2. **分层埋点表 `<h1>埋点需求</h1>`（五列分层，`165 + 82 + 155 + 178 + 200 = 780`）**：
   - 第 2 列（`级别`）按语义着色：
     - **`必要埋点`**：`<td background-color="light-orange" vertical-align="top"><p><b>必要埋点</b></p></td>`
     - **`建议埋点`**：`<td background-color="light-gray" vertical-align="top"><p><b>建议埋点</b></p></td>`（第 5 列必须以 `<b>Insight</b>：...` 写清能分析出的后续策略洞察）。

3. **双列键值表 `<h1>验收与红线</h1>` & `<h1>技术实现方案（研发点击展开）</h1>`（`180 + 600 = 780`）**：
   - 左列加粗验收维度或工程模块名（`180px`），右列写具体量化判定标准或真实代码锚点（`600px`）。

---

## 二、按需配置飞书原生流程画板（`<whiteboard>`）

- 仅当需求存在**多分支路由、阈值判定、降级回退或跨端状态流转**时添加 `<h1>核心流程</h1>`。
- 在 XML 同级创建 `./mmd/<key>.mmd`（使用简洁大白话节点名，节点内特殊字符如括号、比较符务必用双引号包裹 `A["新词数判定"] -->|"≥2 词"| B["推多词扁平表单"]`，零代码函数名）：
  ```xml
  <h1>核心流程</h1>
  <whiteboard type="mermaid" path="@./mmd/flow.mmd"></whiteboard>
  ```
- 文档写入成功后，可通过 `lark-cli` 导出画板缩略预览图目视检查节点文字无重叠、无截断。

---

## 三、飞书发布与末章原生默认折叠（`folded: true`）标准四步

优先直接调用 `scripts/feishu_prd_publish.py` 自动完成以下四步（原地更新已有 PRD 时先用 `lark-cli docs +fetch --doc <doc_id>` 备份旧版本快照到 `scratch/`）：

1. **本地 XML 语法预检**：
   ```bash
   lark-cli docs +script --command parse --content @./prd.xml --format json
   ```
   确认 `data.assessment.status` 不为 `"failed"`。
2. **创建或原地覆盖飞书云文档**（必须在 XML 所在目录执行以正确上传 `@./imgs/*` 与 `@./mmd/*`）：
   ```bash
   # 原地更新（保持 doc_id 与 Jira 链接不变）
   lark-cli docs +update --doc <DOC_ID> --command overwrite --doc-format xml --content @./prd.xml --as user
   # 或新建文档
   lark-cli docs +create --title "<文档标题>" --doc-format xml --content @./prd.xml --as user
   ```
3. **将末章 `<h1>技术实现方案（研发点击展开）</h1>` 设为原生默认折叠**：
   - 先拉取文档顶层块列表找到文本含 `技术实现方案` 的 `heading1`（`block_type == 3`）的 `block_id`：
     ```bash
     lark-cli api GET "/open-apis/docx/v1/documents/<DOC_ID>/blocks" --params '{"page_size":200}' --as user
     ```
   - 调用块样式更新接口将该 `heading1` 折叠（`fields: [3]` 对应 `folded` 属性）：
     ```bash
     lark-cli api PATCH "/open-apis/docx/v1/documents/<DOC_ID>/blocks/<TECH_H1_BLOCK_ID>" \
       --data '{"update_text_style":{"style":{"folded":true},"fields":[3]}}' \
       --as user
     ```
4. **强制回读核验（无回读不交付）**：
   - 再次验证返回块 `heading1.style.folded == true`；
   - 运行 `lark-cli docs +fetch --doc <DOC_ID> --format json --as user` 确认：
     - 全部 `<img>` 标签均位于 `<td>` 内且带有效 `src` token；
     - `<whiteboard>` 已生成真实 `token`；
     - 埋点表完整保留 `必要埋点` 与 `建议埋点`。

---

## 四、Jira Product Discovery 需求卡片极简联动规范

当需求需要建单或同步更新 Jira（如 Jira Product Discovery 需求空间）时：

1. **描述区（Description）极简三要素**：
   - **第 1 行**：**`20~30` 字无前缀一句话直白说明**（严禁写“背景：…方案：…”多段长文；例：`纪要产出后在 Chat 推热词确认卡，参会人自动匹配通讯录真实头像。`）；
   - **第 2 行**：`PRD：https://.../docx/<DOC_ID>`；
   - **第 3 行**：内嵌 1～3 张核心 `@2x` HTML 原型设计图，让人在 Jira 侧栏一眼看清做什么。
2. **必填排期与置顶文档绑定**：
   - 将飞书 PRD 链接绑定到工单置顶 `Documents` 字段；
   - 按排期设置 `正式上线时间` / `上线周`（如有专项里程碑或 Beta 灰度字段同步勾选），主动评估填写 **`开发量（1–5）`** 与 **`影响（1–5）`**，保存后整页刷新目标看板确认卡片可见。
