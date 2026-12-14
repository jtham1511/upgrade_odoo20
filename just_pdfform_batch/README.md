# Just PDF Form - Batch Printing Extension

为 `just_pdfform` 模块添加批量/多记录打印功能。

## 功能特性

✅ **多记录选择** - 从列表视图选择多条记录  
✅ **单个 PDF 输出** - 所有记录合并为一个 PDF 文件（多页）  
✅ **相同设计** - 使用与单记录打印完全相同的 PDF 模板和字段布局  
✅ **零维护成本** - 修改 pdfForm 视图自动应用到批量打印  
✅ **通用兼容** - 支持任何使用 `pdfForm` 视图的模型  

## 安装

1. 模块已放置在 `others/just_pdfform_batch` 目录
2. 重启 Odoo 服务器
3. 更新应用列表：`设置` → `应用` → `更新应用列表`
4. 搜索并安装 "Just PDF Form - Batch Printing"

## 使用方法

### 方法 1：通用使用（适用于所有 pdfForm 模型）

1. 打开任何使用 pdfForm 的模型的列表视图
2. 选择要打印的记录（可多选，按住 Ctrl/Cmd 多选）
3. 点击顶部"动作"按钮
4. 如果已配置快捷动作，直接选择"批量打印 PDF"
5. 如果没有配置，选择"更多" → "批量打印 PDF"
6. 在弹出的向导中确认设置
7. 点击"开始打印"

### 方法 2：为特定模型添加快捷按钮

编辑 `wizard/batch_pdf_print_wizard_views.xml`，取消注释并修改示例代码：

#### 示例：为 sale.order 添加批量打印

```xml
<record id="action_batch_pdf_print_sale_order" model="ir.actions.act_window">
    <field name="name">批量打印销售订单</field>
    <field name="res_model">batch.pdf.print.wizard</field>
    <field name="view_mode">form</field>
    <field name="target">new</field>
    <field name="binding_model_id" ref="sale.model_sale_order"/>
    <field name="binding_view_types">list</field>
</record>
```

修改后升级模块即可在列表视图看到"批量打印销售订单"动作。

## 技术原理

利用 `PDFPrintService` 的原生多页渲染能力：

1. **加载 PDF 模板**（一次性）- 使用 PDF.js 加载背景模板
2. **循环渲染记录** - 为每条记录创建虚拟 `.page` 元素
3. **填充字段数据** - 使用 ORM 读取记录并更新 DOM
4. **调用打印服务** - `PDFPrintService.renderPages()` 处理所有页面
5. **浏览器打印** - `window.print()` 生成最终 PDF

### 核心代码流程

```javascript
// 1. 加载 PDF 模板
await waitForPDFViewerReady();

// 2. 为每条记录创建页面
for (recordId of recordIds) {
    const recordData = await orm.read(model, [recordId]);
    const page = clonePage(templatePage);
    fillFieldsData(page, recordData);
    viewer.appendChild(page);
}

// 3. 调用打印服务
const printService = new PDFPrintService({
    pdfDocument: PDFViewerApp.pdfDocument,
    pagesOverview: buildPagesOverview(pages)
});
await printService.renderPages();
await printService.performPrint();
```

## 性能建议

| 记录数 | 性能 | 建议 |
|-------|------|------|
| 1-20 | ⭐⭐⭐⭐⭐ 优秀 | 推荐 |
| 21-50 | ⭐⭐⭐⭐ 良好 | 推荐 |
| 51-100 | ⭐⭐⭐ 可接受 | 谨慎使用 |
| > 100 | ⭐⭐ 较慢 | 不推荐，考虑 QWeb 报表 |

## 故障排除

### 问题 1：打印对话框没有弹出

**原因**：浏览器屏蔽了弹出窗口。

**解决方案**：
1. 检查浏览器地址栏右侧是否有弹出窗口屏蔽图标
2. 允许该网站的弹出窗口
3. 重新执行打印

### 问题 2：部分记录数据未显示

**原因**：字段名称不匹配或权限问题。

**解决方案**：
1. 打开 pdfForm 视图的编辑模式
2. 检查字段的 `name` 属性是否正确
3. 确保当前用户有权限读取这些字段
4. 查看浏览器控制台（F12）的错误信息

### 问题 3：渲染超时

**原因**：PDF 文件过大或网络慢。

**解决方案**：
1. 减少打印的记录数量
2. 优化 PDF 模板大小（压缩图片）
3. 检查网络连接

### 问题 4：未找到 pdfForm 视图

**错误信息**：`未找到模型 xxx 的 pdfForm 视图`

**解决方案**：
1. 确保目标模型已配置 pdfForm 视图
2. 使用 `just_pdfform` 模块创建 PDF Form 视图
3. 检查视图的 `model` 字段是否正确

### 问题 5：无法提取 PDF 模板 ID

**错误信息**：`无法从视图中提取 PDF 模板 ID`

**解决方案**：
检查 pdfForm 视图的 XML 定义是否包含：
```xml
<pdfForm>
    <pdfTemplate pdfid="123">Template.pdf</pdfTemplate>
    <!-- 字段定义 -->
</pdfForm>
```

## 兼容性

- **Odoo 版本**：18.0
- **依赖模块**：`just_pdfform`, `web`
- **浏览器**：
  - ✅ Chrome/Edge (推荐)
  - ✅ Firefox
  - ✅ Safari
  - ⚠️ IE 不支持

## 开发者说明

### 扩展字段格式化

如果需要自定义字段值的显示格式，修改 `batch_pdf_print_action.js` 中的 `formatFieldValue` 方法：

```javascript
formatFieldValue(value) {
    // 添加自定义格式化逻辑
    if (typeof value === 'number') {
        return value.toFixed(2); // 保留两位小数
    }
    // ... 其他逻辑
    return String(value);
}
```

### 调试模式

在浏览器控制台中启用调试：

```javascript
// 查看 iframe 内容
const iframe = document.querySelector('iframe[t-ref="pdfIframe"]');
console.log(iframe.contentDocument);

// 查看 PDF 页面
console.log(iframe.contentDocument.querySelectorAll('.page'));

// 查看 PDFViewerApplication
console.log(iframe.contentWindow.PDFViewerApplication);
```

## 更新日志

### v18.0.1.0.0 (2024)
- 首次发布
- 支持批量打印功能
- 利用 PDFPrintService 多页渲染
- 通用兼容所有 pdfForm 模型

## 许可证

LGPL-3

## 作者

TCSL - Temple Cloud Solutions Lab

## 支持

如有问题或建议，请联系开发团队或在项目仓库提交 Issue。

