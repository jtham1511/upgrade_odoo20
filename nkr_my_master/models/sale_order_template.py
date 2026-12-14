from odoo import models, fields


class SaleQuotationTemplate(models.Model):
    _inherit = 'sale.order.template'

    def _get_default_general_conditions(self):
        return '''
            <div style="font-family: Arial, sans-serif;">
            <h2 style="text-align: center; color: rgb(135, 206, 235); margin-bottom: 20px;">GENERAL CONDITIONS</h2>
            
            <table style="width: 100%; cellspacing="0" cellpadding="0" class="table-borderless"">
                <tr>
                    <td style="width: 120px; color: rgb(135, 206, 235); vertical-align: top;">General:</td>
                    <td style="width: 30px; color: rgb(135, 206, 235); vertical-align: top;">1.</td>
                    <td style="color: rgb(135, 206, 235);">Any circumstances of any kind whatsoever beyond the control of the Sellers interfering with the production, delivery of transit of the goods sold or any part thereof shall release the Sellers from responsibility for the whole or part of the contract and the Buyers shall have no claim for damages in consequence of any such delay. Any such delay as aforesaid shall not invalidate the contract or any part thereof still to be fulfilled. No claim shall lie against the Sellers in respect of any loss suffered by the Buyers.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Deliveries:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">2.</td>
                    <td style="color: rgb(135, 206, 235);">Dates given for delivery, are approximate only. The delivery of one instalment delivered under this contract shall be considered as a separate contract. Default in delivery of any instalment shall not enable the Buyers to treat the contract as repudiated. Any goods not taken by the Buyers during the continuance of this contract as herein specified may be sold by the Sellers for the account of the Buyers. Delivery must be taken within 7 days of the issue of a delivery order or written advice of arrival, otherwise the Buyers will become liable for storage charges. All payments for goods to be delivered in instalments to be made on due date otherwise the Sellers may at their discretion refuse to deliver further instalments until such payments be made. Buyers must inspect the goods before applying for a delivery order. After acceptance of a delivery order by the Buyers they will be deemed to have accepted the goods.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Deposits:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">3.</td>
                    <td style="color: rgb(135, 206, 235);">Any deposit paid by Buyers to Sellers under this contract is to be counted as a portion of the payment when the Buyers have fulfilled their parts of this contract, but should Buyers fail to fulfil same, then the deposit money is to be forfeited to the Sellers as compensation for losses or damages arising therefrom. If the deposit is not sufficient to cover the damages, the Sellers may claim further compensation.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Guarantees:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">4.</td>
                    <td style="color: rgb(135, 206, 235);">No guarantee is given by the Sellers in respect of the goods or service specified in this contract unless such guarantee is added as a special condition hereto, and any guarantee so given is limited to repair of such parts as Sellers consider necessary. Any subject to wear or tear is generally excluded from any guarantee.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Seller's right to demand Cash before delivery:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">5.</td>
                    <td style="color: rgb(135, 206, 235);">The contract is subject to strict adherence by the Buyers to all terms of payment. The Sellers shall have the right to demand cash before delivery notwithstanding any agreement to the contrary.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Late Payment:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">6.</td>
                    <td style="color: rgb(135, 206, 235);">For overdue payments the Sellers shall have the right to invoice the Buyers for interest on the outstanding balance at the rate of 1 ½% per month and the Buyers agree to pay such interest charges.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Increase in prices, Duty & Tax:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">7.</td>
                    <td style="color: rgb(135, 206, 235);">
                        (a) Should the cost of goods be increased by any circumstances of any kind whatsoever beyond the control of the Sellers including (but not by way of limitation) variations in rates of exchange, devaluation of any relevant currency or increase in relevant rates of freight or insurance, such increase shall be borne by the Buyers.<br><br>
                        (b) Where by any cause whatsoever beyond the control of the Sellers the Sellers shall be called upon to pay any additional freight or incur any other charges and expenses in respect of the carriage of the goods covered by this contract such additional freight, charges or expenses shall be payable by the Buyers to the Sellers in addition to the price quoted.<br><br>
                        (c) Any duty, extra duty assessment, tax, impost levies on the tax shall be paid by the Buyers.
                    </td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Perishable:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">8.</td>
                    <td style="color: rgb(135, 206, 235);">If the goods covered by this contract consist of any goods of a perishable nature Sellers will use every endeavour to select and ship goods of the quality specified but shall not be responsible for the condition of the goods on arrival.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Lien:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">9.</td>
                    <td style="color: rgb(135, 206, 235);">In addition to any right of lien to which the Sellers may be by law entitled, the Sellers shall be entitled to a general lien on all goods of the Buyers in their possession (although such goods or some of them may have been paid for) for the unpaid price of any other goods sold and delivered to the Buyers by the Sellers or any other moneys owing by the Buyers to the Sellers upon this or any other contract.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Happening of certain events:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">10.</td>
                    <td style="color: rgb(135, 206, 235);">Notwithstanding any other conditions general or special, the Sellers shall not be liable to the Buyers or persons claiming under it for any loss or damage whatsoever including consequential loss or damage arising out of or resulting from any circumstances beyond the control of the Sellers or arising out of resulting from any event of force majeure. For this purpose force majeure shall include but not limited to acts of God war insurrections civil commotions delays detention or diversion of ships or shipments strikes explosion lockouts floods acts of government military or civil any event of a similar or dissimilar nature.</td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Sellers Agents and not themselves liable:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">11.</td>
                    <td style="color: rgb(135, 206, 235);">
                        (a) This Contract is subject to confirmation and acceptance by Manufacturers or Suppliers.<br><br>
                        (b) The Sellers contract as Agents and are not to be bound under these conditions but notwithstanding this condition or the other conditions here appearing the Sellers reserve to themselves the right to institute any action against the Buyers under the contract of which these conditions form a part as though the Sellers were principals should the Sellers deem it necessary or expedient so to do.<br><br>
                        (c) The Buyers shall be entitled to the benefits of but subject to the conditions of sale of the actual Manufacturers or Supplier of the goods including all manufacturer's guarantees so far as the latter conditions are not inconsistent with the above conditions.
                    </td>
                </tr>
                <tr>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">Variation:</td>
                    <td style="color: rgb(135, 206, 235); vertical-align: top;">12.</td>
                    <td style="color: rgb(135, 206, 235);">Any variation to the terms herein to be valid must be made in writing to the Sellers and the Sellers consent to the said variation must also be given in writing.</td>
                </tr>
            </table>
        </div>
    '''

    general_conditions = fields.Html(string='General Conditions', default=_get_default_general_conditions, sanitize=False)
