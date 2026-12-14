/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { Component, proxy, useProps } from "@odoo/owl";
import { sortBy } from "@web/core/utils/arrays";
import { registry } from "@web/core/registry";
import { normalizePosition, startResize } from "./utils";

export class FieldsCustomPopover extends Component {
    static template = "pdfForm.fieldCustomPopover";

    props = useProps();

    setup() {
        this.alignmentOptions = [
            { title: _t("Left"), key: "left" },
            { title: _t("Center"), key: "center" },
            { title: _t("Right"), key: "right" },
        ];

        this.alignsOptions = [
            { title: _t("LeftAlign"), key: "left" },
            { title: _t("RightAlign"), key: "right" },
            { title: _t("TopAlign"), key: "up" },
            { title: _t("BottomAlign"), key: "down" },
        ];

        this.sizeOptions = [
            { title: _t("SameWidth"), key: "h" },
            { title: _t("SameHeight"), key: "v" },
            { title: _t("SameSize"), key: "alt" },
        ];

        const isMany2one = this._isMany2oneField();
        
        this.state = proxy({
            type: this.props.type,
            alignment: this.props.position.alignment,
            placeholder: this.props.placeholder,
            invisible: this.props.invisible,
            required: this.props.required,
            readonly: this.props.readonly,
            option_ids: this.props.option_ids,
            position: this.props.position,
            // options: JSON.stringify(this.props.options),
            domain: this.props.domain,
            context: this.props.context,
            widget: this.props.widget,
            widgets: this.getWowlFieldWidgets(this.props.type, this.props.widget),
            relatedFields: [],
            selectedRelatedField: this._extractRelatedField(this.props.name, this.props.options),
            relatedModel: null,
            isMany2one: isMany2one,
        });
        this.typesWithAlignment = new Set(["text", "textarea"]);
        
        // Load related fields if this is a many2one field
        if (isMany2one) {
            this.loadRelatedFields();
        }
    }

    onChange(key, value) {
        this.state[key] = value;
        if (key === "alignment") this.state.position.alignment = value;
    }

    groupChange(key, value) {
        for (var i = 0; i < this.props.selection.length; i++) {
            switch (value) {
                case "left":
                    if (key === "alignment") {
                        Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                            alignment: value,
                        });
                    } else {
                        Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                            posX: this.props.selection[0].data.props.fieldInfo.position.posX,
                        });
                    }
                    break;
                case "center":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        alignment: value,
                    });
                    break;
                case "up":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        posY: this.props.selection[0].data.props.fieldInfo.position.posY,
                    });
                    break;
                case "v":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        height: this.props.selection[0].data.props.fieldInfo.position.height,
                    });
                    break;
                case "h":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        width: this.props.selection[0].data.props.fieldInfo.position.width,
                    });
                    break;
                case "alt":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        height: this.props.selection[0].data.props.fieldInfo.position.height,
                        width: this.props.selection[0].data.props.fieldInfo.position.width,
                    });
                    break;
                case "down":
                    Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                        posY: this.props.selection[i].data.props.fieldInfo.position.posY +
                            this.props.selection[i].data.props.fieldInfo.position.height -
                            this.props.selection[0].data.props.fieldInfo.position.height,
                    });
                    break;
                case "right":
                    if (key === "alignment") {
                        Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                            alignment: value,
                        });
                    } else {
                        Object.assign(this.props.selection[i].data.props.fieldInfo.position, {
                            posX: this.props.selection[i].data.props.fieldInfo.position.posX -
                                this.props.selection[i].data.props.fieldInfo.position.width +
                                this.props.selection[0].data.props.fieldInfo.position.width,
                        });
                    }
                    break;
            }
            var options = this.props.selection[i].data.props.fieldInfo.position;
            const normalizedPosX =
                Math.round(normalizePosition(options.posX, options.width) * 1000) / 1000;
            const normalizedPosY =
                Math.round(normalizePosition(options.posY, options.height) * 1000) / 1000;
            Object.assign(this.props.selection[i].el.style, {
                top: `${normalizedPosY * 100}%`,
                left: `${normalizedPosX * 100}%`,
                width: `${options.width * 100}%`,
                height: `${options.height * 100}%`,
                "text-align": `${options.alignment}`,
            });
        }
        this.props.saveChanges(true);
    }

    parseInteger(value) {
        return parseInt(value);
    }

    onValidate() {
        this.props.onValidate(this.state);
    }

    get showAlignment() {
        return this.typesWithAlignment.has(this.props.type);
    }

    getWowlFieldWidgets(
        fieldType,
        currentKey = "",
        blacklistedKeys = [],
        debug = false
    ) {
        const wowlFieldRegistry = registry.category("fields");
        const widgets = [];
        for (const [widgetKey, Component] of wowlFieldRegistry.getEntries()) {
            if (widgetKey !== currentKey) {
                // always show the current widget
                // Widget dosn't explicitly supports the field's type
                if (!Component.supportedTypes || !Component.supportedTypes.includes(fieldType)) {
                    continue;
                }
                // Widget is view-specific or is blacklisted
                if (widgetKey.includes(".") || blacklistedKeys.includes(widgetKey)) {
                    continue;
                }
            }
            widgets.push([widgetKey, Component.displayName]);
        }
        return sortBy(widgets, (el) => el[1] || el[0]);
    }

    _isMany2oneField() {
        // Check if type is many2one or name ends with _id
        const isMany2oneType = this.props.type === 'many2one';
        const hasIdSuffix = this.props.name && this.props.name.endsWith('_id');
        return isMany2oneType || hasIdSuffix;
    }

    _extractRelatedField(fieldName, options) {
        // First check if related_field is in options (new approach)
        if (options && options.related_field) {
            return options.related_field;
        }
        
        // Fallback: Extract related field from dot notation field name (backward compatibility)
        if (fieldName && fieldName.includes('.')) {
            return fieldName.split('.')[1];
        }
        
        return '';
    }

    async loadRelatedFields() {
        if (!this._isMany2oneField()) return;
        
        try {
            const resModel = this.props.resModel || this.env.activeElement?.resModel;
            const fieldName = this.props.name.split('.')[0]; // Remove related field part if exists
            
            // Try to get the field definition from fieldInfo first
            let relatedModel = null;
            if (this.props.fieldInfo && this.props.fieldInfo.field && this.props.fieldInfo.field.relation) {
                relatedModel = this.props.fieldInfo.field.relation;
            } else {
                // Fallback: search for the field in ir.model.fields
                const fields = await this.env.services.orm.searchRead(
                    'ir.model.fields',
                    [['name', '=', fieldName], ['model_id.model', '=', resModel]],
                    ['relation'],
                    {limit: 1}
                );
                
                if (fields && fields.length > 0 && fields[0].relation) {
                    relatedModel = fields[0].relation;
                }
            }
            
            if (relatedModel) {
                this.state.relatedModel = relatedModel;
                await this.fetchRelatedModelFields(relatedModel);
            }
        } catch (error) {
            console.warn('Could not load related fields:', error);
        }
    }

    async fetchRelatedModelFields(modelName) {
        try {
            // Get displayable field types
            const displayableTypes = ['char', 'text', 'date', 'datetime', 'integer', 
                                    'float', 'monetary', 'boolean', 'selection'];
            
            const model = await this.env.services.orm.searchRead(
                'ir.model',
                [['model', '=', modelName]],
                ['id']
            );
            
            if (!model || model.length === 0) return;
            
            const fields = await this.env.services.orm.searchRead(
                'ir.model.fields',
                [['model_id', '=', model[0].id], ['ttype', 'in', displayableTypes]],
                ['name', 'field_description', 'ttype'],
                {order: 'name'}
            );
            
            this.state.relatedFields = fields || [];
        } catch (error) {
            console.warn('Could not fetch related model fields:', error);
            this.state.relatedFields = [];
        }
    }

    onRelatedFieldChange(value) {
        this.state.selectedRelatedField = value;
        
        // Store related field in options instead of changing field name
        // This avoids Odoo view validation errors with dot notation
        if (value) {
            // Add related_field to options
            this.updateFieldOptions({related_field: value});
        } else {
            // Remove related_field from options
            this.updateFieldOptions({related_field: null});
        }
    }

    updateFieldOptions(newOptions) {
        // Update options in the parent component
        if (this.props.onOptionsChange) {
            const currentOptions = this.props.options || {};
            const updatedOptions = {...currentOptions, ...newOptions};
            this.props.onOptionsChange(updatedOptions);
        }
    }

}
