/** @odoo-module **/

import { Component, onMounted, onWillUnmount, signal, t, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useBus } from "@web/core/utils/hooks";
import { debounce } from "@web/core/utils/timing";
import { getFieldDomain } from "@web/model/relational_model/utils";
import { useSpecialData } from "@web/views/fields/relational_utils";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class Many2ManyCheckboxesHorizontalField extends Component {
    static template = "just_pdfform.Many2ManyCheckboxesHorizontalField";
    props = useProps({
        ...standardFieldProps,
        domain: t.or([t.array(), t.function()]).optional(),
        context: t.object().optional(),
    });
    containerRef = signal(null);

    setup() {
        this.specialData = useSpecialData((orm, props) => {
            const { relation } = props.record.fields[props.name];
            const domain = getFieldDomain(props.record, props.name, props.domain);
            return orm.call(relation, "web_name_search", [], {
                name: "",
                domain,
                context: this.props.context || {},
                specification: { display_name: {} },
            });
        });
        // these two sets track pending changes in the relation, and allow us to
        // batch consecutive changes into a single replaceWith, thus saving
        // unnecessary potential intermediate onchanges
        this.idsToAdd = new Set();
        this.idsToRemove = new Set();
        this.debouncedCommitChanges = debounce(this.commitChanges.bind(this), 500);
        useBus(this.props.record.model.bus, "NEED_LOCAL_CHANGES", this.commitChanges.bind(this));
        onWillUnmount(this.commitChanges.bind(this));
        
        // Apply alignment from parent's text-align
        onMounted(() => {
            this.applyAlignment();
        });
    }
    
    applyAlignment() {
        const container = this.containerRef();
        if (!container) return;
        const parent = container.parentElement;
        if (!parent) return;
        
        // First try to read from parent's inline style attribute (most reliable)
        let textAlign = null;
        const parentStyle = parent.getAttribute('style') || '';
        const textAlignMatch = parentStyle.match(/text-align\s*:\s*([^;]+)/i);
        if (textAlignMatch) {
            textAlign = textAlignMatch[1].trim();
        }
        
        // Fallback to computed style if not found in inline style
        if (!textAlign) {
            const computedStyle = window.getComputedStyle(parent);
            textAlign = computedStyle.textAlign || 'left';
        }
        
        // Normalize text-align value
        textAlign = textAlign.toLowerCase().trim();
        
        // Apply text-align to container (for inline-table alignment)
        container.style.textAlign = textAlign;
    }

    get items() {
        return this.specialData.data;
    }

    isSelected(item) {
        return this.props.record.data[this.props.name].currentIds.includes(item.id);
    }

    commitChanges() {
        if (this.idsToAdd.size === 0 && this.idsToRemove.size === 0) {
            return;
        }
        const result = this.props.record.data[this.props.name].addAndRemove({
            add: [...this.idsToAdd],
            remove: [...this.idsToRemove],
        });
        this.idsToAdd.clear();
        this.idsToRemove.clear();
        return result;
    }

    onChange(resId, checked) {
        if (checked) {
            if (this.idsToRemove.has(resId)) {
                this.idsToRemove.delete(resId);
            } else {
                this.idsToAdd.add(resId);
            }
        } else {
            if (this.idsToAdd.has(resId)) {
                this.idsToAdd.delete(resId);
            } else {
                this.idsToRemove.add(resId);
            }
        }
        this.debouncedCommitChanges();
    }
}

export const many2ManyCheckboxesHorizontalField = {
    component: Many2ManyCheckboxesHorizontalField,
    displayName: _t("Checkboxes (Horizontal)"),
    supportedTypes: ["many2many"],
    isEmpty: () => false,
    extractProps(fieldInfo, dynamicInfo) {
        return {
            domain: dynamicInfo.domain,
            context: dynamicInfo.context,
        };
    },
};

registry.category("fields").add("many2many_checkboxes_horizontal", many2ManyCheckboxesHorizontalField);

