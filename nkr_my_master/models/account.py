from odoo import api, fields, models, _
from odoo import models, fields, _
from odoo.tools import SQL
from odoo.tools.misc import format_date
from dateutil.relativedelta import relativedelta
from itertools import chain
from odoo.addons.account_reports.models.account_aged_partner_balance import AgedPartnerBalanceCustomHandler as CustomAgedPartnerBalanceHandler

class AgedPartnerBalanceCustomHandler(models.AbstractModel):
    _inherit = 'account.aged.partner.balance.report.handler'

    def _custom_line_postprocessor(self, report, options, lines):

        # [Original request] Remove payment_reference text from unfolded journal item labels in Aged reports
        # Keep invoice numbers visible on unfolded journal item labels in Aged reports.
        #
        # Odoo's standard label can be in the form "INVxx (reference)".  In NKR,
        # account.move.payment_reference is relabelled as "Voucher No." and can contain
        # the same value as the invoice number.  Removing payment_reference blindly turns
        # "INVxx (POxx)" into just "(POxx)", which hides the invoice number in the
        # Aged Receivable first column.
        for line in lines:
            line_id = line.get('id', '')
            model, model_id = report._get_model_info_from_id(line_id)
            if model == 'account.move.line' and model_id and line.get('name'):
                aml = self.env['account.move.line'].browse(model_id)
                move = aml.move_id
                payment_ref = move.payment_reference
                move_name = move.name if move.name and move.name != '/' else ''

                if payment_ref and payment_ref != move_name:
                    clean_name = line['name'].replace(payment_ref, '').strip(' -')
                    clean_name = ' '.join(clean_name.split())
                    line['name'] = clean_name or line['name']

                if move_name and move_name not in line['name']:
                    line['name'] = f"{move_name} {line['name']}".strip()
                    
        # Fix TOTAL line names before existing logic ---- FIX NAME (remove ref)
        for line in lines:
            line_id = line.get('id', '')
            if '|total' in line_id and '~res.partner~' in line_id:
                partner_part = line_id.split('~res.partner~')
                if len(partner_part) > 1:
                    partner_id_str = partner_part[1].split('|')[0]
                    if partner_id_str.isdigit():
                        partner = self.env['res.partner'].browse(int(partner_id_str))
                        line['name'] = f"Total {partner.name}"

        partner_lines_map = {}

        # Sort line dicts by partner
        for line in lines:
            model, model_id = report._get_model_info_from_id(line['id'])
            if model == 'res.partner':
                partner_lines_map[model_id] = line

        if partner_lines_map:
            for partner, line_dict in zip(
                    self.env['res.partner'].browse(partner_lines_map),
                    partner_lines_map.values()
            ):
                line_dict['trust'] = partner.with_company(partner.company_id or self.env.company).trust

                # FIX NAME (remove ref)
                if line_dict.get('name'):
                    line_dict['name'] = partner.name

        return lines

    def _prepare_partner_values(self):
        res = super()._prepare_partner_values()
        res['partner_ref'] = None
        res['partner_lob'] = None
        res['assigned_sales_person'] = None
        res['payment_term'] = None
        return res


    def _aged_partner_report_custom_engine_common(self, options, internal_type, current_groupby, next_groupby, offset=0, limit=None):
        report = self.env['account.report'].browse(options['report_id'])
        report._check_groupby_fields((next_groupby.split(',') if next_groupby else []) + ([current_groupby] if current_groupby else []))

        def minus_days(date_obj, days):
            return fields.Date.to_string(date_obj - relativedelta(days=days))

        aging_date_field = SQL.identifier('invoice_date') if options['aging_based_on'] == 'base_on_invoice_date' else SQL.identifier('date_maturity')
        date_to = fields.Date.from_string(options['date']['date_to'])

        # period0 = At Date
        # period1 to period4 = interval-based (30/60/90/120 days etc.)
        # period5 = > 6 months
        # period6 = > 1 year
        # period7 = > 2 years
        # period8 = older (everything before)

        interval = options['aging_interval']
        periods = [(False, fields.Date.to_string(date_to))]

        # period1 to period4: interval based
        for i in range(4):
            start_date = minus_days(date_to, (interval * i) + 1)
            end_date = minus_days(date_to, interval * (i + 1))
            periods.append((start_date, end_date))

        # period5: end of period4 → back 6 months (chained)
        p5_start_date = date_to - relativedelta(days=interval * 4 + 1)
        p5_end_date = p5_start_date - relativedelta(months=6)
        p5_start = fields.Date.to_string(p5_start_date)
        p5_end = fields.Date.to_string(p5_end_date)

        # period6: end of period5 → back 1 year (chained)
        p6_start_date = p5_end_date - relativedelta(days=1)
        p6_end_date = p6_start_date - relativedelta(years=1)
        p6_start = fields.Date.to_string(p6_start_date)
        p6_end = fields.Date.to_string(p6_end_date)

        # period7: end of period6 → back 2 years (chained)
        p7_start_date = p6_end_date - relativedelta(days=1)
        p7_end_date = p7_start_date - relativedelta(years=2)
        p7_start = fields.Date.to_string(p7_start_date)
        p7_end = fields.Date.to_string(p7_end_date)

        # period8: older — everything before period7
        p8_start_date = p7_end_date - relativedelta(days=1)
        p8_start = fields.Date.to_string(p8_start_date)

        periods.append((p5_start, p5_end))  # period5: > 6 months
        periods.append((p6_start, p6_end))  # period6: > 1 year
        periods.append((p7_start, p7_end))  # period7: > 2 year
        periods.append((p8_start, False))  # period8: older

        # Since we added the first period in the list we have to do one less iteration
        # nb_periods = len(
        #     [column for column in options['columns'] if column['expression_label'].startswith('period')]) - 1
        # for i in range(nb_periods):
        #     start_date = minus_days(date_to, (interval * i) + 1)
        #     end_date = minus_days(date_to, interval * (i + 1)) if i < nb_periods - 1 else False
        #     periods.append((start_date, end_date))

        def build_result_dict(report, query_res_lines):
            rslt = {f'period{i}': 0 for i in range(len(periods))}
            rslt.update({f'period{i + 9}': 0 for i in range(len(periods))})

            for query_res in query_res_lines:
                for i in range(len(periods)):
                    rslt[f'period{i}'] += query_res.get(f'period{i}', 0) or 0
                    rslt[f'period{i + 9}'] += query_res.get(f'period{i + 9}', 0) or 0

            # Detect invoice currency
            currency = None
            query_res = query_res_lines[0]
            if query_res.get('currency_id') and len(query_res['currency_id']) == 1:
                currency = self.env['res.currency'].browse(query_res['currency_id'][0])

            partner_ref = None
            assigned_sales_person = None
            partner_lob = None
            payment_term = None
            if query_res.get('partner_id') and len(query_res['partner_id']) == 1:
                partner_id = query_res['partner_id'][0]
                if partner_id:
                    partner = self.env['res.partner'].browse(partner_id)
                    partner_ref = partner.ref or ''
                    if partner.assigned_sales_persion_id:
                        assigned_sales_person = partner.assigned_sales_persion_id.name
                    if partner.partner_lob:
                        partner_lob = partner.partner_lob.name
                    if internal_type == 'asset_receivable' and partner.property_payment_term_id:
                        payment_term = partner.property_payment_term_id.name
                    if internal_type == 'liability_payable' and partner.property_supplier_payment_term_id:
                        payment_term = partner.property_supplier_payment_term_id.name

            if current_groupby == 'id':
                query_res = query_res_lines[0]
                currency = self.env['res.currency'].browse(query_res['currency_id'][0]) if len(
                    query_res['currency_id']) == 1 else None

                if currency:
                    for i in range(len(periods)):
                        val = rslt[f'period{i + 9}']
                        if val:
                            rslt[f'period{i + 9}'] = f"{currency.symbol} {currency.round(val):.2f}"
                        else:
                            rslt[f'period{i + 9}'] = ""

                rslt.update({
                    'invoice_date': query_res['invoice_date'][0] if len(query_res['invoice_date']) == 1 else None,
                    'due_date': query_res['due_date'][0] if len(query_res['due_date']) == 1 else None,
                    'amount_currency': query_res['amount_currency'],
                    'currency_id': query_res['currency_id'][0] if len(query_res['currency_id']) == 1 else None,
                    'currency': currency.display_name if currency else None,
                    'account_name': query_res['account_name'][0] if len(query_res['account_name']) == 1 else None,
                    'total': None,
                    'has_sublines': query_res['aml_count'] > 0,
                    'partner_ref': partner_ref,
                    'assigned_sales_person': assigned_sales_person,
                    'partner_lob': partner_lob,
                    'payment_term': payment_term,
                    # Needed by the custom_unfold_all_batch_data_generator, to speed-up unfold_all
                    'partner_id': query_res['partner_id'][0] if query_res['partner_id'] else None,
                })
            else:
                for i in range(len(periods)):
                    rslt[f'period{i + 9}'] = None

                rslt.update({
                    'invoice_date': None,
                    'partner_ref': partner_ref,
                    'assigned_sales_person': assigned_sales_person,
                    'partner_lob': partner_lob,
                    'payment_term': payment_term,
                    'due_date': None,
                    'amount_currency': None,
                    'currency_id': None,
                    'currency': None,
                    'account_name': None,
                    'total': sum(rslt[f'period{i}'] for i in range(len(periods))),
                    'has_sublines': False,
                })

            return rslt

        # Build period table
        period_table_format = ('(VALUES %s)' % ','.join("(%s, %s, %s)" for period in periods))
        params = list(chain.from_iterable(
            (period[0] or None, period[1] or None, i)
            for i, period in enumerate(periods)
        ))
        period_table = SQL(period_table_format, *params)

        # Build query
        query = report._get_report_query(options, 'strict_range', domain=[('account_id.account_type', '=', internal_type)])
        account_alias = query.left_join(lhs_alias='account_move_line', lhs_column='account_id', rhs_table='account_account', rhs_column='id', link='account_id')
        account_code = self.env['account.account']._field_to_sql(account_alias, 'code', query)

        always_present_groupby = SQL("period_table.period_index, account_move_line.currency_id")
        if current_groupby:
            groupby_field_sql = self.env['account.move.line']._field_to_sql("account_move_line", current_groupby, query)
            select_from_groupby = SQL("%s AS grouping_key,", groupby_field_sql)
            groupby_clause = SQL("%s, %s", groupby_field_sql, always_present_groupby)
        else:
            select_from_groupby = SQL()
            groupby_clause = always_present_groupby
        multiplicator = -1 if internal_type == 'liability_payable' else 1
        company_currency_query = SQL(',').join(
            SQL("""
                CASE WHEN period_table.period_index = %(period_index)s
                THEN %(multiplicator)s * SUM(%(balance_select)s)
                ELSE 0 END AS %(column_name)s
                """,
                period_index=i,
                multiplicator=multiplicator,
                column_name=SQL.identifier(f"period{i}"),
                balance_select=report._currency_table_apply_rate(SQL(
                    "account_move_line.balance - COALESCE(part_debit.amount, 0) + COALESCE(part_credit.amount, 0)"
                )),
            )
            for i in range(len(periods))
        )

        invoice_currency_query = SQL(',').join(
            SQL("""
                CASE WHEN period_table.period_index = %(period_index)s
                THEN %(multiplicator)s * SUM(
                    account_move_line.amount_currency
                    - COALESCE(part_debit.debit_amount_currency,0)
                    + COALESCE(part_credit.credit_amount_currency,0)
                )
                ELSE 0 END AS %(column_name)s
            """,
                period_index=i,
                multiplicator=multiplicator,
                column_name=SQL.identifier(f"period{i + 9}")
                )
            for i in range(len(periods))
        )

        select_period_query = SQL(',').join([
            company_currency_query,
            invoice_currency_query
        ])
        tail_query = report._get_engine_query_tail(offset, limit)
        query = SQL(
            """
            WITH period_table(date_start, date_stop, period_index) AS (%(period_table)s)

            SELECT
                %(select_from_groupby)s
                %(multiplicator)s * (
                    SUM(account_move_line.amount_currency)
                    - COALESCE(SUM(part_debit.debit_amount_currency), 0)
                    + COALESCE(SUM(part_credit.credit_amount_currency), 0)
                ) AS amount_currency,
                ARRAY_AGG(DISTINCT account_move_line.partner_id) AS partner_id,
                ARRAY_AGG(account_move_line.payment_id) AS payment_id,
                ARRAY_AGG(DISTINCT account_move_line.invoice_date) AS invoice_date,
                ARRAY_AGG(DISTINCT COALESCE(account_move_line.%(aging_date_field)s, account_move_line.date)) AS report_date,
                ARRAY_AGG(DISTINCT %(account_code)s) AS account_name,
                ARRAY_AGG(DISTINCT COALESCE(account_move_line.%(aging_date_field)s, account_move_line.date)) AS due_date,
                ARRAY_AGG(DISTINCT account_move_line.currency_id) AS currency_id,
                COUNT(account_move_line.id) AS aml_count,
                ARRAY_AGG(%(account_code)s) AS account_code,
                %(select_period_query)s

            FROM %(table_references)s

            JOIN account_journal journal ON journal.id = account_move_line.journal_id
            %(currency_table_join)s

            LEFT JOIN LATERAL (
                SELECT
                    SUM(part.amount) AS amount,
                    SUM(part.debit_amount_currency) AS debit_amount_currency,
                    part.debit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date_to)s AND part.debit_move_id = account_move_line.id
                GROUP BY part.debit_move_id
            ) part_debit ON TRUE

            LEFT JOIN LATERAL (
                SELECT
                    SUM(part.amount) AS amount,
                    SUM(part.credit_amount_currency) AS credit_amount_currency,
                    part.credit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date_to)s AND part.credit_move_id = account_move_line.id
                GROUP BY part.credit_move_id
            ) part_credit ON TRUE

            JOIN period_table ON
                (
                    period_table.date_start IS NULL
                    OR COALESCE(account_move_line.%(aging_date_field)s, account_move_line.date) <= DATE(period_table.date_start)
                )
                AND
                (
                    period_table.date_stop IS NULL
                    OR COALESCE(account_move_line.%(aging_date_field)s, account_move_line.date) >= DATE(period_table.date_stop)
                )

            WHERE %(search_condition)s

            GROUP BY %(groupby_clause)s

            HAVING
                ROUND(SUM(%(having_debit)s), %(currency_precision)s) != 0
                OR ROUND(SUM(%(having_credit)s), %(currency_precision)s) != 0

            ORDER BY %(groupby_clause)s

            %(tail_query)s
            """,
            account_code=account_code,
            period_table=period_table,
            select_from_groupby=select_from_groupby,
            select_period_query=select_period_query,
            multiplicator=multiplicator,
            aging_date_field=aging_date_field,
            table_references=query.from_clause,
            currency_table_join=report._currency_table_aml_join(options),
            date_to=date_to,
            search_condition=query.where_clause,
            groupby_clause=groupby_clause,
            having_debit=report._currency_table_apply_rate(SQL("CASE WHEN account_move_line.balance > 0  THEN account_move_line.balance else 0 END - COALESCE(part_debit.amount, 0)")),
            having_credit=report._currency_table_apply_rate(SQL("CASE WHEN account_move_line.balance < 0  THEN -account_move_line.balance else 0 END - COALESCE(part_credit.amount, 0)")),
            currency_precision=self.env.company.currency_id.decimal_places,
            tail_query=tail_query,
        )

        self.env.cr.execute(query)
        query_res_lines = self.env.cr.dictfetchall()

        if not current_groupby:
            return build_result_dict(report, query_res_lines)
        else:
            rslt = []

            all_res_per_grouping_key = {}
            for query_res in query_res_lines:
                grouping_key = query_res['grouping_key']
                if current_groupby == 'id':
                    currency_id = query_res['currency_id'][0] if query_res['currency_id'] else None
                    internal_key = (grouping_key, currency_id)
                else:
                    internal_key = (grouping_key, None)
                all_res_per_grouping_key.setdefault(internal_key, []).append(query_res)

            for (grouping_key, _currency_id), lines in all_res_per_grouping_key.items():
                rslt.append((grouping_key, build_result_dict(report, lines)))

            return rslt

    def _common_custom_unfold_all_batch_data_generator(self, internal_type, report, options, lines_to_expand_by_function):
        rslt = {} # In the form {full_sub_groupby_key: all_column_group_expression_totals for this groupby computation}
        report_periods = 18 # The report has 18 periods

        for expand_function_name, lines_to_expand in lines_to_expand_by_function.items():
            for line_to_expand in lines_to_expand: # In standard, this loop will execute only once
                if expand_function_name == '_report_expand_unfoldable_line_with_groupby':
                    report_line_id = report._get_res_id_from_line_id(line_to_expand['id'], 'account.report.line')
                    expressions_to_evaluate = report.line_ids.expression_ids.filtered(lambda x: x.report_line_id.id == report_line_id and x.engine == 'custom')

                    if not expressions_to_evaluate:
                        continue

                    for column_group_key, column_group_options in report._split_options_per_column_group(options).items():
                        # Get all aml results by partner
                        aml_data_by_partner = {}
                        for aml_id, aml_result in self._aged_partner_report_custom_engine_common(column_group_options, internal_type, 'id', None):
                            aml_result['aml_id'] = aml_id
                            aml_data_by_partner.setdefault(aml_result['partner_id'], []).append(aml_result)

                        # Iterate on results by partner to generate the content of the column group
                        partner_expression_totals = rslt.setdefault(f"[{report_line_id}]=>partner_id", {})\
                                                        .setdefault(column_group_key, {expression: {'value': []} for expression in expressions_to_evaluate})
                        for partner_id, aml_data_list in aml_data_by_partner.items():
                            partner_values = self._prepare_partner_values()
                            for i in range(9):
                                partner_values[f'period{i}'] = 0  # MYR periods 0-8
                            for i in range(9):
                                partner_values[f'period{i + 9}'] = ''  # Inv Curr periods 9-17
                            partner_values['total'] = 0

                            # Build expression totals under the right key
                            partner_aml_expression_totals = rslt.setdefault(f"[{report_line_id}]partner_id:{partner_id}=>id", {})\
                                                                .setdefault(column_group_key, {expression: {'value': []} for expression in expressions_to_evaluate})
                            for aml_data in aml_data_list:
                                for i in range(9):
                                    period_value = aml_data.get(f'period{i}', 0) or 0
                                    partner_values[f'period{i}'] += period_value
                                    partner_values['total'] += period_value
                                # inv currency — copy as string, don't sum
                                for i in range(9):
                                    inv_key = f'period{i + 9}'
                                    partner_values[inv_key] = aml_data.get(inv_key, '') or ''

                                for expression in expressions_to_evaluate:
                                    partner_aml_expression_totals[expression]['value'].append(
                                        (aml_data['aml_id'], aml_data[expression.subformula])
                                    )

                            # Copy string fields from the partner (only once — not per line)
                            if aml_data_list:
                                first_aml = aml_data_list[0]
                                partner_values['partner_ref'] = first_aml.get('partner_ref', '')
                                partner_values['partner_lob'] = first_aml.get('partner_lob', '')
                                partner_values['assigned_sales_person'] = first_aml.get('assigned_sales_person', '')
                                partner_values['payment_term'] = first_aml.get('payment_term', '')

                            for expression in expressions_to_evaluate:
                                partner_expression_totals[expression]['value'].append(
                                    (partner_id, partner_values[expression.subformula])
                                )

        return rslt

def _custom_options_initializer(self, report, options, previous_options=None):
    res = super(CustomAgedPartnerBalanceHandler, self)._custom_options_initializer(report, options, previous_options=previous_options)

    hidden_columns = set()

    options['multi_currency'] = report.env.user.has_group('base.group_multi_currency')
    options['show_currency'] = options['multi_currency'] and (previous_options or {}).get('show_currency', False)
    options['no_xlsx_currency_code_columns'] = True
    if not options['show_currency']:
        hidden_columns.update(['currency'])

    options['show_account'] = (previous_options or {}).get('show_account', False)
    if not options['show_account']:
        hidden_columns.add('account_name')

    options['columns'] = [
        column for column in options['columns']
        if column['expression_label'] not in hidden_columns
    ]

    # # Hide custom columns in HTML view
    # if not options.get('export_mode'):
    #     options['columns'] = [
    #         col for col in options['columns']
    #         if col.get('expression_label') not in
    #            ( 'partner_lob')
    #     ]

    date_to = fields.Date.from_string(options['date']['date_to'])
    options['aging_based_on'] = previous_options.get('aging_based_on') or 'base_on_maturity_date'
    options['aging_interval'] = previous_options.get('aging_interval') or 30
    interval = options['aging_interval']
    # Chained — each period starts from where the previous one ended
    p5_start_date = date_to - relativedelta(days=interval * 4 + 1)
    p5_end_date = p5_start_date - relativedelta(months=6)

    p6_start_date = p5_end_date - relativedelta(days=1)
    p6_end_date = p6_start_date - relativedelta(years=1)

    p7_start_date = p6_end_date - relativedelta(days=1)
    p7_end_date = p7_start_date - relativedelta(years=2)

    p8_start_date = p7_end_date - relativedelta(days=1)

    now = fields.Datetime.context_timestamp(self.env.user, fields.Datetime.now())
    datetime_str = now.strftime('%d/%m/%Y %H:%M:%S')


    for column in options['columns']:
        label = column['expression_label']

        if not label.startswith('period'):
            continue

        period_number = int(label.replace('period', ''))

        if period_number == 0:
            continue

        elif period_number in (1, 2, 3, 4):
            i = period_number - 1
            period_start = date_to - relativedelta(days=interval * (i + 1))
            period_end = date_to - relativedelta(days=(interval * i) + 1)

            column['name'] = (
                f"{format_date(self.env, period_start, date_format='dd/MM/yy')} "
                f"to {format_date(self.env, period_end, date_format='dd/MM/yy')}"
            )

        elif period_number == 9:
            column['name'] = "(Inv Curr) At Date"

        elif period_number in (10, 11, 12, 13):
            i = period_number - 10
            period_start = date_to - relativedelta(days=interval * (i + 1))
            period_end = date_to - relativedelta(days=(interval * i) + 1)

            column['name'] = (
                f"(Inv Curr) {format_date(self.env, period_start, date_format='dd/MM/yy')} "
                f"to {format_date(self.env, period_end, date_format='dd/MM/yy')}"
            )

        if options.get('column_headers'):
            for header_row in options['column_headers']:
                for header in header_row:
                    if header.get('name') and 'As of' in header['name']:
                        header['name'] = f"As of {datetime_str}"

    return res

CustomAgedPartnerBalanceHandler._custom_options_initializer = _custom_options_initializer


class GeneralLedgerCustomHandler(models.AbstractModel):
    _inherit = 'account.general.ledger.report.handler'

    def _get_aml_values(self, report, options, expanded_account_ids, offset=0, limit=None):
        rslt, has_more = super()._get_aml_values(
            report, options, expanded_account_ids, offset=offset, limit=limit
        )

        # collect partner ids
        partner_ids = set()
        for account_vals in rslt.values():
            for aml_vals in account_vals.values():
                for col_group in aml_vals.values():
                    pid = col_group.get('partner_id')
                    if pid:
                        partner_ids.add(pid)

        # fetch refs in batch
        partners = {
            p.id: (p.ref or '')
            for p in self.env['res.partner'].browse(partner_ids)
        }

        # inject partner_ref
        for account_vals in rslt.values():
            for aml_vals in account_vals.values():
                for col_group in aml_vals.values():
                    pid = col_group.get('partner_id')
                    col_group['partner_ref'] = partners.get(pid, '')

        return rslt, has_more

    def _get_aml_line(self, report, parent_line_id, options, eval_dict, init_bal_by_col_group):
        line = super()._get_aml_line(
            report, parent_line_id, options, eval_dict, init_bal_by_col_group
        )
        for column, col_dict in zip(options['columns'], line['columns']):
            if column['expression_label'] == 'partner_ref':
                partner_ref = ''
                for cg in eval_dict.values():
                    # col_dict['name'] = cg.get('partner_ref', '') or ''
                    partner_ref = cg.get('partner_ref', '') or ''
                    break
                col_dict['name'] = partner_ref
                col_dict['no_format'] = partner_ref
                col_dict['no_format_name'] = partner_ref
        return line