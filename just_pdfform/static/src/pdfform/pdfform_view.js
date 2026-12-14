/** @odoo-module **/

import { registry } from "@web/core/registry";
import { PdfFormController } from "./pdfform_controller";
import { _t } from "@web/core/l10n/translation";
import { FormArchParser } from "@web/views/form/form_arch_parser";
import { RelationalModel } from "@web/model/relational_model/relational_model";
import { FormRenderer } from "@web/views/form/form_renderer";
import { FormCompiler } from "@web/views/form/form_compiler";

/**
 * The offline cache only knows the standard view types: a pdfForm view is never
 * made available offline.
 */
export class PdfFormModel extends RelationalModel {
    _setAvailableOffline() {}
}

export const PdfFormView = {
    display_name: _t('Pdf Form'),
    icon: 'fork_right',
    multi_record: false,
    searchable: false,

    // Disable search
    withSearchPanel: false,
    withSearchBar: false,

    type: 'pdfForm',
    viewType: 'pdfForm',

    Controller: PdfFormController,
    Model: PdfFormModel,

    props: (props, view, config) => {
        const { arch, relatedModels, resModel } = props;
        const archInfo = new FormArchParser().parse(arch, relatedModels, resModel);
        
        const pdftemplate = arch.getElementsByTagName("pdfTemplate")[0];
        archInfo.activeActions.template = arch.getAttribute('template');

        const modelParams = {
            pdfTemplate: {viewId:config.viewId, 
                id: pdftemplate ? parseInt(pdftemplate.getAttribute('pdfid')) : undefined, 
                name: pdftemplate ? pdftemplate.textContent || 'no PDF' : ' no PDF ', activeActions: archInfo.activeActions,},
            config: config,
            fields: props.fields,
        };

        return {
            ...props,
            className: `${props.className || ""} o_diagram_plus_view h-100`,
            Model: view.Model,
            Renderer: FormRenderer,
            Compiler: FormCompiler,
            buttonTemplate: "web.FormView.Buttons",
            buttonDialogTemplate: "web.FormView.DialogButtons",
            archInfo,
            modelParams,
        };
    },
};

registry.category("views").add("pdfForm", PdfFormView);
