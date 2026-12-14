/** @odoo-module **/

import { NotificationPlugin } from "@web/core/notifications/notification_plugin";
import { registry } from "@web/core/registry";
import { Component, onMounted, usePlugin, useRef, useState, xml } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { ActionManagerPlugin } from "@web/webclient/actions/action_plugin";

/**
 * 批量 PDF 打印客户端动作
 * 利用 PDFPrintService 的多页渲染能力
 */
class BatchPDFPrintAction extends Component {
    static template = xml`
        <div class="o_batch_pdf_print_action d-flex flex-column align-items-center justify-content-center" 
             style="height: 100vh; background: #f8f9fa;">
            
            <div class="card shadow-lg" style="width: 600px;">
                <div class="card-header bg-primary text-white">
                    <h4 class="mb-0">
                        <i class="oi me-2" data-icon="print"/>
                        批量 PDF 打印
                    </h4>
                </div>
                
                <div class="card-body">
                    <div class="text-center mb-4">
                        <h2 class="display-4 text-primary">
                            <span t-esc="this.state.processedCount"/> / <span t-esc="this.state.totalCount"/>
                        </h2>
                        <p class="text-muted">已处理记录</p>
                    </div>
                    
                    <div class="progress mb-3" style="height: 30px;">
                        <div class="progress-bar progress-bar-striped progress-bar-animated bg-primary" 
                             role="progressbar" 
                             t-att-style="'width: ' + this.state.progress + '%'"
                             t-att-aria-valuenow="this.state.progress"
                             aria-valuemin="0" 
                             aria-valuemax="100">
                            <span class="fw-bold" t-esc="this.state.progress + '%'"/>
                        </div>
                    </div>
                    
                    <div class="alert" t-att-class="this.state.status === 'error' ? 'alert-danger' : this.state.status === 'success' ? 'alert-success' : 'alert-info'" role="alert">
                        <strong t-esc="this.state.message"/>
                    </div>
                    
                    <div t-if="this.state.status === 'printing'" class="text-center">
                        <div class="spinner-border text-primary" role="status">
                            <span class="visually-hidden">处理中...</span>
                        </div>
                        <p class="mt-2 text-muted">正在渲染 PDF 页面...</p>
                    </div>
                    
                    <div t-if="this.state.status === 'error'" class="text-center mt-3">
                        <button class="btn btn-secondary" t-on-click="this.closeAction">
                            <i class="oi me-1" data-icon="close"/>关闭
                        </button>
                    </div>
                </div>
            </div>
            
            <!-- 隐藏的 iframe 用于渲染 -->
            <iframe t-custom-ref="pdfIframe" 
                    style="position: fixed; top: -9999px; left: -9999px; width: 1200px; height: 800px; border: none;"
                    t-att-src="this.pdfViewerURL"/>
        </div>
    `;
    
    setup() {
        this.orm = useService("orm");
        this.notification = usePlugin(NotificationPlugin);
        this.action = usePlugin(ActionManagerPlugin);
        
        this.iframeRef = useRef("pdfIframe");
        
        this.state = useState({
            processedCount: 0,
            totalCount: this.props.action.params.record_ids.length,
            progress: 0,
            status: 'init', // init | loading | rendering | printing | success | error
            message: '正在初始化...'
        });
        
        // 构建 PDF 查看器 URL
        const pdfTemplateId = this.props.action.params.pdf_template_id;
        this.pdfViewerURL = `/web/static/lib/pdfjs/web/viewer.html?file=/web/content/${pdfTemplateId}#pagemode=none`;
        
        onMounted(() => this.startBatchPrinting());
    }
    
    async startBatchPrinting() {
        try {
            this.updateState('loading', '正在加载 PDF 模板...');
            
            // 等待 iframe 加载完成
            await this.waitForIframeLoad();
            
            this.updateState('rendering', '正在等待 PDF.js 初始化...');
            
            // 等待 PDF.js 初始化
            await this.waitForPDFViewerReady();
            
            this.updateState('rendering', '正在渲染记录页面...');
            
            // 渲染所有记录为页面
            await this.renderAllRecords();
            
            this.updateState('printing', '正在生成 PDF 文件...');
            
            // 执行打印
            await this.executePrint();
            
            this.updateState('success', 'PDF 生成成功！');
            
            this.notification.add("批量打印完成！", { type: "success" });
            
            // 3秒后自动关闭
            setTimeout(() => this.closeAction(), 3000);
            
        } catch (error) {
            console.error("批量打印失败:", error);
            this.updateState('error', `打印失败: ${error.message || '未知错误'}`);
            this.notification.add(`打印失败: ${error.message}`, { type: "danger" });
        }
    }
    
    updateState(status, message) {
        this.state.status = status;
        this.state.message = message;
    }
    
    waitForIframeLoad() {
        return new Promise((resolve, reject) => {
            const iframe = this.iframeRef.el;
            
            const timeout = setTimeout(() => {
                reject(new Error('iframe 加载超时'));
            }, 30000); // 30秒超时
            
            const checkLoad = () => {
                try {
                    if (iframe.contentDocument && iframe.contentDocument.readyState === 'complete') {
                        clearTimeout(timeout);
                        resolve();
                    } else {
                        setTimeout(checkLoad, 100);
                    }
                } catch (e) {
                    clearTimeout(timeout);
                    reject(new Error('无法访问 iframe 内容'));
                }
            };
            
            if (iframe.contentDocument && iframe.contentDocument.readyState === 'complete') {
                clearTimeout(timeout);
                resolve();
            } else {
                iframe.onload = () => {
                    clearTimeout(timeout);
                    resolve();
                };
                checkLoad();
            }
        });
    }
    
    async waitForPDFViewerReady() {
        const iframe = this.iframeRef.el;
        let attempts = 0;
        const maxAttempts = 100; // 10秒
        
        while (attempts < maxAttempts) {
            try {
                const app = iframe.contentWindow.PDFViewerApplication;
                
                if (app && app.pdfDocument && app.pdfViewer && app.pdfViewer.pagesCount > 0) {
                    // 额外等待确保第一页完全渲染
                    await new Promise(resolve => setTimeout(resolve, 1000));
                    return;
                }
            } catch (e) {
                // 忽略访问错误
            }
            
            await new Promise(resolve => setTimeout(resolve, 100));
            attempts++;
        }
        
        throw new Error('PDF 查看器初始化超时');
    }
    
    async renderAllRecords() {
        const iframe = this.iframeRef.el;
        const doc = iframe.contentDocument;
        const viewer = doc.querySelector('#viewer');
        
        if (!viewer) {
            throw new Error('找不到 PDF viewer 容器');
        }
        
        // 获取原始页面作为模板
        const templatePage = doc.querySelector('.page');
        if (!templatePage) {
            throw new Error('找不到 PDF 页面模板');
        }
        
        const recordIds = this.props.action.params.record_ids;
        const model = this.props.action.params.model;
        
        // 为每条记录创建页面
        for (let i = 0; i < recordIds.length; i++) {
            const recordId = recordIds[i];
            
            // 读取记录数据
            const recordData = await this.orm.call(
                model,
                'read',
                [[recordId]]
            );
            
            if (!recordData || recordData.length === 0) {
                console.warn(`跳过记录 ${recordId}: 无法读取数据`);
                continue;
            }
            
            // 创建或重用页面
            let page;
            if (i === 0) {
                // 第一条记录：重用原始页面
                page = templatePage;
            } else {
                // 后续记录：克隆页面
                page = templatePage.cloneNode(true);
                page.dataset.pageNumber = i + 1;
                viewer.appendChild(page);
            }
            
            // 填充字段数据
            this.fillFieldsData(page, recordData[0]);
            
            // 更新进度
            this.state.processedCount = i + 1;
            this.state.progress = Math.round(((i + 1) / recordIds.length) * 90); // 90% 用于渲染
        }
        
        // 等待所有页面渲染完成
        await new Promise(resolve => setTimeout(resolve, 500));
    }
    
    fillFieldsData(pageElement, recordData) {
        /**
         * 填充页面中的字段数据
         * 查找所有带 name 属性的元素并更新值
         */
        const fieldElements = pageElement.querySelectorAll('[name]');
        
        for (const fieldEl of fieldElements) {
            const fieldName = fieldEl.getAttribute('name');
            
            if (!fieldName || !(fieldName in recordData)) {
                continue;
            }
            
            const value = this.formatFieldValue(recordData[fieldName]);
            
            // 更新文本内容
            const textElements = fieldEl.querySelectorAll('.o_field_char, .o_field_text, .o_field_integer, .o_field_float, .o_field_monetary, span, div');
            for (const el of textElements) {
                if (el.childNodes.length === 1 && el.childNodes[0].nodeType === Node.TEXT_NODE) {
                    el.textContent = value;
                }
            }
            
            // 更新 input/textarea
            const inputs = fieldEl.querySelectorAll('input, textarea');
            for (const input of inputs) {
                input.value = value;
            }
        }
    }
    
    formatFieldValue(value) {
        /**
         * 格式化字段值用于显示
         */
        if (value === false || value === null || value === undefined) {
            return '';
        }
        
        // Many2one: [id, name]
        if (Array.isArray(value) && value.length === 2 && typeof value[0] === 'number') {
            return value[1] || '';
        }
        
        // Many2many/One2many: 显示数量
        if (Array.isArray(value)) {
            return `${value.length} item(s)`;
        }
        
        // Boolean
        if (typeof value === 'boolean') {
            return value ? 'Yes' : 'No';
        }
        
        // Date/Datetime
        if (value && typeof value === 'string' && /^\d{4}-\d{2}-\d{2}/.test(value)) {
            return value.split(' ')[0]; // 简单日期格式
        }
        
        return String(value);
    }
    
    async executePrint() {
        const iframe = this.iframeRef.el;
        const doc = iframe.contentDocument;
        const PDFViewerApp = iframe.contentWindow.PDFViewerApplication;
        
        if (!PDFViewerApp || !PDFViewerApp.pdfDocument) {
            throw new Error('PDF 文档未就绪');
        }
        
        // 构建 pagesOverview
        const pages = doc.querySelectorAll('.page');
        const pagesOverview = Array.from(pages).map(() => ({
            width: 595,   // A4 宽度 (pt)
            height: 842   // A4 高度 (pt)
        }));
        
        // 获取 PDFPrintService 构造函数
        const PDFPrintServiceClass = iframe.contentWindow.PDFPrintService;
        
        if (!PDFPrintServiceClass) {
            throw new Error('PDFPrintService 不可用');
        }
        
        // 创建打印服务实例
        const printService = new PDFPrintServiceClass({
            pdfDocument: PDFViewerApp.pdfDocument,
            pagesOverview: pagesOverview,
            printContainer: doc.querySelector('#printContainer'),
            printResolution: 150
        });
        
        try {
            // 执行打印流程
            printService.layout();
            await printService.renderPages();
            
            this.state.progress = 95;
            
            await printService.performPrint();
            
            this.state.progress = 100;
            
            // 等待打印对话框关闭
            await new Promise(resolve => setTimeout(resolve, 1000));
            
        } finally {
            // 清理
            if (printService && printService.destroy) {
                printService.destroy();
            }
        }
    }
    
    closeAction() {
        this.action.doAction({ type: 'ir.actions.act_window_close' });
    }
}

// 注册客户端动作
registry.category("actions").add("batch_pdf_print_action", BatchPDFPrintAction);

