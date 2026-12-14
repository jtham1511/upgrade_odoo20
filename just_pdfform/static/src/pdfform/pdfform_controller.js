/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { onWillStart, t, usePlugin, useProps, useScope } from "@odoo/owl";
import { NotificationPlugin } from "@web/core/notifications/notification_plugin";
import { onWillRender } from "@web/owl2/utils";
import { PdfFormTemplateBody } from "./pdfform_body";
import { SearchBar } from "@web/search/search_bar/search_bar";
import { CogMenu } from "@web/search/cog_menu/cog_menu";
import { Layout } from "@web/search/layout";
import { FormController, formControllerProps } from "@web/views/form/form_controller";
import { FormStatusIndicator } from "@web/views/form/form_status_indicator/form_status_indicator";
import { evaluateExpr, evaluateBooleanExpr } from "@web/core/py_js/py";

export class PdfFormController extends FormController {
    static template = "pdfForm.Template";
    static components = {
        PdfFormTemplateBody,
        Layout,
        SearchBar,
        CogMenu,
        FormStatusIndicator,
    };

    props = useProps({
        ...formControllerProps,
        modelParams: t.object(),
    });

    setup() {
        super.setup();
        const params = this.props.modelParams;
        this.pdfTemplate = params.pdfTemplate;
        this.pdfTemplate.editor_view = this.props.context.active_model === "ir.ui.view";
        this.pdfTemplate.xmlDoc = this.archInfo.xmlDoc;
        this.fields = params.fields;
        this.templateExpr = this.pdfTemplate.activeActions.template || "1";
        this.notification = usePlugin(NotificationPlugin);
        if (this.pdfTemplate.editor_view) {
            this.canCreate = false;
            this.canEdit = false;
        }

        // Components rendered inside the PDF.js iframe are mounted as sub-roots
        // of this component, so that they share its environment (model, services).
        const scope = useScope();
        this.mountComponent = (Comp, props, target) => {
            const root = scope.app.createRoot(Comp, {
                props,
                pluginManager: scope.pluginManager,
            });
            root.mount(target);
            return root;
        };
        this.childEnv = {
            env: this.env,
            models: this.props.relatedModels,
            resModel: this.props.resModel,
            mountComponent: this.mountComponent,
        };

        if (this.pdfTemplate.id === undefined) {
            this.notification.add(_t("The template doesn't exist anymore."), {
                title: _t("Warning"),
                type: "warning",
            });
        } else {
            this.attachmentLocation = `/web/content/${this.pdfTemplate.id}`;
            onWillStart(() => this.fetchAttachment());
        }

        onWillRender(() => this.computePdfFields());
    }

    /**
     * The record shown is the one the action was opened from (active_id); in the
     * template editor (opened from ir.ui.view) a new record is used as a canvas.
     */
    get modelParams() {
        const params = super.modelParams;
        const { context } = this.props;
        const resId =
            context.active_model === "ir.ui.view"
                ? false
                : context.active_id || this.props.resId || false;
        params.config.resId = resId;
        params.config.resIds = resId ? [resId] : [];
        return params;
    }

    beforeVisibilityChange() {
        if (this.pdfTemplate.editor_view) {
            return;
        }
        return super.beforeVisibilityChange();
    }

    computePdfFields() {
        const record = this.model.root;
        const evalContext = record.evalContextWithVirtualIds;
        const activeActions = this.pdfTemplate.activeActions;
        activeActions.template = evaluateBooleanExpr(this.templateExpr, evalContext);
        this.pdfFields = Object.entries(this.archInfo.fieldNodes).map(([key, conn]) => {
            conn.position = evaluateExpr(conn.attrs.position || "{}");
            const fieldReadonly = evaluateBooleanExpr(conn.readonly || "False", evalContext);
            const readonly =
                !activeActions.edit || fieldReadonly || !record.isInEdition || false;
            if (readonly) {
                conn.options.no_open = true;
            }
            return {
                field: conn.field,
                props: {
                    id: key,
                    name: conn.name,
                    record,
                    fieldInfo: conn,
                    readonly,
                    invisible: evaluateBooleanExpr(conn.invisible || "False", evalContext),
                    required: evaluateBooleanExpr(conn.required || "False", evalContext),
                },
            };
        });
    }

    async fetchAttachment() {
        const attachment = await this.orm.call(
            "ir.attachment",
            "read",
            [[this.pdfTemplate.id], ["mimetype", "name"]],
            { context: this.props.context }
        );
        this.templateAttachment = attachment[0];
        this.PdfFormTemplate = attachment[0];
        this.pdfTemplate.hasTemplate = attachment.length > 0;
    }
}
