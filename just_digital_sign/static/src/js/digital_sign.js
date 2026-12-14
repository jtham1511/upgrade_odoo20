/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { SignatureDialog } from "@web/core/signature/signature_dialog";
import { useService } from "@web/core/utils/hooks";
import { imageUrl } from "@web/core/utils/urls";
import { fileTypeMagicWordMap } from "@web/views/fields/image/image_field";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component, proxy, onMounted, t, useProps } from "@odoo/owl";
import { user } from "@web/core/user";

const placeholder = "/web/static/img/placeholder.png";

/**
 * Odoo 20: binary values in record.data are objects ({ content, checksum, ... })
 * or false. Older formats (a base64 string or a "123 bytes" size string) are
 * still accepted so the widget keeps working on any binary-like field.
 */
function getBinaryContent(value) {
    if (!value) {
        return null;
    }
    if (typeof value === "object") {
        return value.content || null;
    }
    // A size string ("12.3 Kb") means the content lives on the server.
    return /^\d+(\.\d*)? \w+$/.test(value) ? null : value;
}

export class DigitalSignField extends Component {
    static template = "web.digitalSignField";
    props = useProps({
        ...standardFieldProps,
        defaultFont: t.string(),
        fullName: t.string().optional(),
        signatureField: t.string().optional(),
        height: t.number().optional(),
        width: t.number().optional(),
        signState: t.string().optional(),
        signStateValue: t.string().optional(),
    });

    setup() {
        this.displaySignatureRatio = 1;

        this.dialogService = useService("dialog");
        this.orm = useService("orm");
        this.state = proxy({
            isValid: true,
            showImage: false,
        });

        const { resId, resModel, signName } = this.getSignRes();
        this.resId = resId;
        this.resModel = resModel;
        this.signName = signName;

        onMounted(() => {
            if (this.value) {
                this.state.showImage = true;
            }
            if (this.props.signState !== undefined && this.props.record.data[this.props.signState]) {
                this.state.showImage = true;
            }
        });
    }

    get showImage() {
        if (!this.state.isValid) {
            return false;
        }
        const { signState, record } = this.props;
        return Boolean(
            this.state.showImage ||
            this.value ||
            (signState !== undefined && record.data[signState])
        );
    }

    get rawCacheKey() {
        return this.value?.checksum || this.props.record.data.write_date;
    }

    get getUrl() {
        const { fullName, name } = this.props;
        const content = getBinaryContent(this.value);
        if (fullName || !content) {
            if (!this.resId) {
                return placeholder;
            }
            return imageUrl(this.resModel, this.resId, this.props.signatureField || name, {
                unique: this.rawCacheKey,
            });
        }
        // Use magic-word technique for detecting image type
        const magic = fileTypeMagicWordMap[content[0]] || "png";
        return `data:image/${magic};base64,${content}`;
    }

    get sizeStyle() {
        let { width, height } = this.props;

        if (!this.value) {
            if (width && height) {
                width = Math.min(width, this.displaySignatureRatio * height);
                height = width / this.displaySignatureRatio;
            } else if (width) {
                height = width / this.displaySignatureRatio;
            } else if (height) {
                width = height * this.displaySignatureRatio;
            }
        }

        let style = "";
        if (width) {
            style += `width:${width}px; max-width:${width}px;`;
        }
        if (height) {
            style += `height:${height}px; max-height:${height}px;`;
        }
        return style;
    }

    get value() {
        return this.props.record.data[this.props.name];
    }

    getSignRes() {
        var resUserId = false;
        const { fullName, record } = this.props;
        let signName;
        if (fullName) {
            const fullNameData = record.data[fullName];
            if (record.fields[fullName].type === "many2one") {
                // If m2o is empty, it will have falsy value in recordData
                signName = fullNameData && fullNameData.display_name;
                resUserId = fullNameData && fullNameData.id;
            } else {
                //signName = fullNameData;
                signName = user.name;
            }
            return { 'resId': resUserId, 'resModel': 'res.users', 'signName': signName };
        } else {
            signName = user.name;
            return { 'resId': record.resId, 'resModel': record.resModel, 'signName': signName };
        }
    }

    onClickSignature() {
        if (!this.props.readonly) {
            const nameAndSignatureProps = {
                mode: "auto",
                displaySignatureRatio: 3,
                signatureType: "signature",
                noInputName: true,
            };

            const { fullName, record } = this.props;
            let defaultName = this.signName === "" ? undefined : this.signName;
            // if (fullName) {
            //     defaultName = record.data.name;
            //     //defaultName = this.signName === "" ? undefined : this.signName;
            // }

            nameAndSignatureProps.defaultFont = this.props.defaultFont;

            const dialogProps = {
                defaultName,
                nameAndSignatureProps,
                uploadSignature: (signature) => this.uploadSignature(signature),
            };
            this.dialogService.add(SignatureDialog, dialogProps);
        }
    }

    onLoadFailed() {
        this.state.isValid = false;
        this.state.showImage = false;
        // this.notification.add(_t("Could not display the selected image"), {
        //     type: "danger",
        // });
    }

    /**
     * Upload the signature image if valid and close the dialog.
     *
     * @private
     */
    async uploadSignature({ signatureImage }) {
        const file = signatureImage.split(",")[1];
        let { name, signatureField } = this.props;

        if (signatureField) {
            name = signatureField;
        }
        const writeOp = this.resModel === "res.users" ? "writeSign" : "write";
        await this.orm.call(this.resModel, writeOp, [[this.resId], {
            [name]: file,
        }]);

        await this.props.record.load();
        this.state.showImage = true;
        if (this.props.signState !== undefined) {
            let signStateValue = this.props.signStateValue;
            if (signStateValue === "default") {
                signStateValue = this.signName;
            }
            await this.props.record.update({ [this.props.signState]: signStateValue });
        }
    }
}

export const digitalSignField = {
    component: DigitalSignField,
    fieldDependencies: [{ name: "write_date", type: "datetime" }],
    supportedOptions: [
        {
            label: _t("Prefill with"),
            name: "full_name",
            type: "field",
            availableTypes: ["char", "many2one"],
            help: _t("The selected field will be used to pre-fill the signature"),
        },
        {
            label: _t("Signed State Field"),
            name: "sign_state",
            type: "selection",
            help: _t("The selected field will be used to state the signature"),
        },
        {
            label: _t("Default font"),
            name: "default_font",
            type: "string",
        },
        {
            label: _t("Size"),
            name: "size",
            type: "selection",
            choices: [
                { label: _t("Small"), value: "[0,90]" },
                { label: _t("Medium"), value: "[0,180]" },
                { label: _t("Large"), value: "[0,270]" },
            ],
        },
        {
            label: _t("Preview image field"),
            name: "signatureField",
            type: "field",
            availableTypes: ["binary"],
        },
    ],
    extractProps: ({ attrs, options }) => ({
        defaultFont: options.default_font || "",
        fullName: options.full_name,
        signState: options.signState? options.signState[0] || undefined : undefined,
        signStateValue: options.signState ? options.signState[1] || undefined : undefined,
        signatureField: options.signatureField,
        height: options.size ? options.size[1] || undefined : attrs.height,
        width: options.size ? options.size[0] || undefined : attrs.width,
    }),
};

registry.category("fields").add("digitalsign", digitalSignField);