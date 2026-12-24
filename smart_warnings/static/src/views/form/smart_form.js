/** @odoo-module */

import { parseXML } from "@web/core/utils/xml";
import { FormCompiler } from "@web/views/form/form_compiler";
import { FormRenderer } from "@web/views/form/form_renderer";
import { markup, onWillStart, useEffect } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";


patch(FormRenderer.prototype, {
    /*
    * Re-write to calculate smart alerts when a record is opened, saved, or reloaded
    */
    setup() {
        super.setup();
        // FormRenderer's own state is used by the form compiler: extend it, do not replace it
        this.state.smartAlerts = undefined;
        this.orm = useService("orm");
        this.smartAlertsRequest = 0;
        this.smartAlertsKey = undefined;
        let initialRequest;
        // A save updates the same record without triggering onWillUpdateProps: observe the record itself
        useEffect(() => {
            const { record } = this.props;
            const { resId, resModel, dirty, data } = record;
            if (data && !dirty) {
                initialRequest = this._onRenderSmartAlerts(resModel, resId);
            }
        });
        onWillStart(() => initialRequest);
    },
    /*
    * The method to get topical smart alerts and rerender the component
    */
    async _onRenderSmartAlerts(resModel, resId) {
        const request = ++this.smartAlertsRequest;
        const key = `${resModel},${resId}`;
        if (key !== this.smartAlertsKey) {
            // do not show alerts of the previous record
            this.smartAlertsKey = key;
            this.state.smartAlerts = undefined;
        }
        let smartAlerts = [];
        if (resId && resModel && resModel !== "smart.warning") {
            smartAlerts = await this.orm.call(
                "smart.warning", "action_return_warnings", [resModel, resId],
            );
        }
        if (request !== this.smartAlertsRequest) {
            return; // a newer request is in progress
        }
        smartAlerts.forEach(alert => {
            alert.name = markup(alert.name);
            alert.description = markup(alert.description);
        });
        this.state.smartAlerts = smartAlerts.length ? smartAlerts : undefined;
    },
});

patch(FormCompiler.prototype, {
    /*
    * Re-write to locate smart alerts DOM element
    * We have to use such an idiotic way instead of creating a container to avoid inehritance issues.
    * Regretfully, this is how Odoo owl works
    * For example, accountMoveRender will lack a component dependence then
    */
    compileForm(el, params) {
        const form = super.compileForm(el, params);
        const statusBar = form.querySelector(".o_form_statusbar");
        const template = `<t t-if="__comp__.state.smartAlerts">
            <t t-foreach="__comp__.state.smartAlerts" t-as="smartWarning" t-key="smartWarning.id">
                <div t-attf-class="alert alert-#{smartWarning.css_class} smart_alert" role="alertdialog">
                    <div role="alertdialog">
                        <strong><t t-out="smartWarning.name"/></strong> <t t-out="smartWarning.description"/>
                    </div>
                </div>
            </t>
        </t>`;
        const SmartAlertsWrapper = parseXML(template);
        if (statusBar) {
            statusBar.parentElement.insertBefore(SmartAlertsWrapper, statusBar.nextSibling);
        } else if (form.querySelector(".o_form_sheet_bg")) {
            form.querySelector(".o_form_sheet_bg").prepend(SmartAlertsWrapper);
        } else {
            form.prepend(SmartAlertsWrapper);
        };
        return form
    },
});
