# Just PDF Form - Batch Printing 安装和使用指南

## 📦 快速安装步骤

### 1. 模块已就绪

模块文件已创建在：
```
others/just_pdfform_batch/
├── __init__.py
├── __manifest__.py
├── wizard/
│   ├── __init__.py
│   ├── batch_pdf_print_wizard.py
│   └── batch_pdf_print_wizard_views.xml
├── security/
│   └── ir.model.access.csv
├── static/
│   └── src/
│       └── js/
│           └── batch_pdf_print_action.js
├── README.md
└── INSTALLATION.md (本文件)
```

### 2. 重启 Odoo 服务器

```bash
# 停止 Odoo
# 然后重新启动
./odoo-bin -c odoo.conf
```

### 3. 更新应用列表

1. 登录 Odoo
2. 进入 `设置` → `应用`
3. 点击右上角 `更新应用列表` 按钮
4. 在弹出对话框中点击 `更新`

### 4. 安装模块

1. 在应用列表中搜索 "Batch Printing" 或 "批量打印"
2. 找到 "Just PDF Form - Batch Printing" 模块
3. 点击 `安装` 按钮

## 🎯 第一次使用

### 前提条件

确保您有一个使用 `pdfForm` 视图的模型。如果没有，请先使用 `just_pdfform` 模块创建一个。

### 测试步骤

1. **打开列表视图**
   - 例如：打开使用了 pdfForm 的销售订单列表

2. **选择多条记录**
   - 勾选多个记录的复选框
   - 或使用 Ctrl+Click 多选

3. **触发批量打印**
   - 点击顶部 `动作` 按钮
   - 选择 `批量打印 PDF`（如果没有，选择 `更多` → 继续查找）

4. **确认设置**
   - 向导会自动检测 pdfForm 视图
   - 检查 PDF 模板 ID 是否正确
   - 点击 `开始打印`

5. **等待处理**
   - 进度条显示处理进度
   - 完成后自动弹出打印对话框

6. **打印或保存**
   - 选择打印机或保存为 PDF
   - 所有记录在一个 PDF 文件中（多页）

## 🔧 为特定模型配置快捷按钮

### 示例：为销售订单添加快捷按钮

1. **编辑视图文件**

打开 `others/just_pdfform_batch/wizard/batch_pdf_print_wizard_views.xml`

2. **取消注释示例代码**

找到文件底部的注释示例：

```xml
<!-- 示例 1：为 sale.order 添加批量打印 -->
<!--
<record id="action_batch_pdf_print_sale_order" model="ir.actions.act_window">
    <field name="name">批量打印销售订单</field>
    <field name="res_model">batch.pdf.print.wizard</field>
    <field name="view_mode">form</field>
    <field name="target">new</field>
    <field name="binding_model_id" ref="sale.model_sale_order"/>
    <field name="binding_view_types">list</field>
</record>
-->
```

3. **取消注释并保存**

```xml
<!-- 示例 1：为 sale.order 添加批量打印 -->
<record id="action_batch_pdf_print_sale_order" model="ir.actions.act_window">
    <field name="name">批量打印销售订单</field>
    <field name="res_model">batch.pdf.print.wizard</field>
    <field name="view_mode">form</field>
    <field name="target">new</field>
    <field name="binding_model_id" ref="sale.model_sale_order"/>
    <field name="binding_view_types">list</field>
</record>
```

4. **升级模块**

```bash
# 命令行升级
./odoo-bin -c odoo.conf -u just_pdfform_batch -d your_database

# 或在界面升级
设置 → 应用 → 搜索 "Batch Printing" → 升级
```

5. **测试**

打开销售订单列表，选择多条记录，点击 `动作`，应该会看到 `批量打印销售订单` 选项。

## 🎨 自定义配置

### 为自定义模型添加批量打印

假设您有一个自定义模型 `x_custom_certificate`：

```xml
<record id="action_batch_pdf_print_custom_cert" model="ir.actions.act_window">
    <field name="name">批量打印证书</field>
    <field name="res_model">batch.pdf.print.wizard</field>
    <field name="view_mode">form</field>
    <field name="target">new</field>
    <!-- 重要：修改这里的模型引用 -->
    <field name="binding_model_id" ref="your_module.model_x_custom_certificate"/>
    <field name="binding_view_types">list</field>
</record>
```

**注意事项：**
- `binding_model_id` 必须指向正确的模型
- 该模型必须已经配置了 pdfForm 视图
- `ref` 格式：`module_name.model_model_name`

## 🔍 验证安装

### 检查模块是否正确安装

```python
# 在 Odoo shell 中执行
./odoo-bin shell -c odoo.conf -d your_database

>>> self.env['ir.module.module'].search([('name', '=', 'just_pdfform_batch')])
# 应该返回一条记录，state 为 'installed'
```

### 检查模型是否注册

```python
>>> self.env['batch.pdf.print.wizard']
# 应该返回模型对象，不报错
```

### 检查客户端动作是否注册

在浏览器控制台（F12）中：

```javascript
// 检查动作是否注册
odoo.__DEBUG__.services["action.registry"].get("batch_pdf_print_action");
// 应该返回 BatchPDFPrintAction 类
```

## 🐛 常见问题排查

### 问题 1：找不到模块

**症状**：应用列表中搜索不到 "Batch Printing"

**解决方案**：
1. 确认文件路径正确：`others/just_pdfform_batch/`
2. 检查 `__manifest__.py` 文件是否存在
3. 重启 Odoo 服务器
4. 更新应用列表（需要开发者模式）

### 问题 2：安装失败

**症状**：点击安装后报错

**可能原因**：
- 缺少依赖模块 `just_pdfform`
- 文件权限问题

**解决方案**：
```bash
# 1. 确保 just_pdfform 已安装
# 2. 检查文件权限
ls -la others/just_pdfform_batch/
chmod -R 644 others/just_pdfform_batch/*
chmod 755 others/just_pdfform_batch/
chmod 755 others/just_pdfform_batch/wizard/
chmod 755 others/just_pdfform_batch/security/
chmod 755 others/just_pdfform_batch/static/
```

### 问题 3：动作菜单中没有"批量打印"

**症状**：安装成功，但列表视图的动作菜单中没有批量打印选项

**解决方案**：
1. 检查是否为该模型配置了快捷按钮
2. 如果没有配置，使用"更多"菜单中的通用选项
3. 或按照上面的说明为该模型添加快捷按钮

### 问题 4：JavaScript 错误

**症状**：点击"开始打印"后浏览器报错

**检查步骤**：
1. 打开浏览器控制台（F12）
2. 查看错误信息
3. 常见错误：
   - `PDFViewerApplication is not defined` → PDF.js 未加载
   - `Cannot read property 'pdfDocument' of undefined` → PDF 未就绪
   - `iframe.contentWindow.PDFPrintService is not a constructor` → PDF.js 版本不兼容

**解决方案**：
- 确保 `just_pdfform` 模块版本兼容
- 清除浏览器缓存
- 使用 Chrome 或 Firefox 浏览器

## 📊 性能优化建议

### 1. 记录数量限制

在向导中添加数量验证：

```python
# 在 batch_pdf_print_wizard.py 的 action_print 方法中添加
def action_print(self):
    self.ensure_one()
    
    import json
    record_ids = json.loads(self.record_ids_json)
    
    # 添加数量限制
    if len(record_ids) > 100:
        raise UserError(_(
            '一次最多打印 100 条记录。\n'
            '您选择了 %d 条记录，请减少选择数量。'
        ) % len(record_ids))
    
    # ... 其他代码
```

### 2. 分批处理

对于大量记录，可以修改 JavaScript 实现分批加载：

```javascript
// 在 batch_pdf_print_action.js 中
async renderAllRecords() {
    const batchSize = 10; // 每批处理 10 条
    
    for (let i = 0; i < recordIds.length; i += batchSize) {
        const batch = recordIds.slice(i, i + batchSize);
        await this.renderBatch(batch);
        
        // 给浏览器喘息时间
        await new Promise(resolve => setTimeout(resolve, 100));
    }
}
```

## 📝 下一步

### 扩展功能建议

1. **添加打印预览**
   - 在执行打印前显示预览界面
   - 允许用户调整页面顺序

2. **PDF 下载选项**
   - 直接下载 PDF 文件而不弹出打印对话框
   - 使用 PDF.js 的 download 功能

3. **自定义页面布局**
   - 支持 A4、Letter 等不同纸张大小
   - 支持横向/纵向切换

4. **记录过滤**
   - 在向导中添加过滤条件
   - 支持按字段值筛选

## 🎉 完成！

恭喜！您已成功安装和配置 `just_pdfform_batch` 模块。

如有任何问题，请参考：
- **README.md** - 完整功能说明
- **INSTALLATION.md** (本文件) - 安装指南
- 浏览器控制台 - 调试信息

祝使用愉快！🚀

