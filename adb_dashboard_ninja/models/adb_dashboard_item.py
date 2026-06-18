# -*- coding: utf-8 -*-
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

from .st_date_filter import (
    DATE_FILTER_SELECTION,
    ITEM_DATE_FILTER_SELECTION,
    get_date_filter_label,
    get_date_range,
    format_date_display,
    _parse_custom_datetime,
)

ITEM_TYPES = [
    ('tile', 'KPI Tile'),
    ('line_chart', 'Line Chart'),
    ('bar_chart', 'Bar Chart'),
    ('horizontal_bar', 'Horizontal Bar Chart'),
    ('area_chart', 'Area Chart'),
    ('pie_chart', 'Pie Chart'),
    ('doughnut_chart', 'Doughnut Chart'),
    ('polar_area', 'Polar Area Chart'),
    ('radar_chart', 'Radar Chart'),
    ('scatter_chart', 'Scatter Chart'),
    ('funnel_chart', 'Funnel Chart'),
    ('list_view', 'List View'),
    ('todo', 'To-Do List'),
]

AGGREGATE_FUNCTIONS = [
    ('count', 'Count'),
    ('sum', 'Sum'),
    ('avg', 'Average'),
    ('min', 'Minimum'),
    ('max', 'Maximum'),
]

CHART_TYPES = {
    'line_chart', 'bar_chart', 'horizontal_bar', 'area_chart',
    'pie_chart', 'doughnut_chart', 'polar_area', 'radar_chart',
    'scatter_chart', 'funnel_chart',
}

DEFAULT_COLORS = [
    '#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6',
    '#06b6d4', '#ec4899', '#14b8a6', '#f97316', '#6366f1',
]

GROUP_INTERVALS = [
    ('day', 'Day'),
    ('week', 'Week'),
    ('month', 'Month'),
    ('quarter', 'Quarter'),
    ('year', 'Year'),
]


class StDashboardItem(models.Model):
    _name = 'adb.dashboard.item'
    _description = 'ST Dashboard Item'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    board_id = fields.Many2one('adb.dashboard.board', required=True, ondelete='cascade')
    sequence = fields.Integer(default=10)
    item_type = fields.Selection(ITEM_TYPES, default='tile', required=True)
    model_id = fields.Many2one('ir.model', string='Data Model', ondelete='cascade')
    model_name = fields.Char(related='model_id.model', store=True)
    domain = fields.Char(default='[]', help='Odoo domain filter applied to records.')
    date_field_id = fields.Many2one(
        'ir.model.fields',
        string='Date Field',
        domain="[('model_id', '=', model_id), ('ttype', 'in', ['date', 'datetime'])]",
    )
    date_filter = fields.Selection(
        ITEM_DATE_FILTER_SELECTION,
        string='Date Filter',
        default='board',
        help='Use Dashboard Filter applies the global dashboard date filter. '
             'Choose another option to set a different filter for this item only.',
    )
    date_from = fields.Datetime(string='Custom Start Date')
    date_to = fields.Datetime(string='Custom End Date')
    measure_field_id = fields.Many2one(
        'ir.model.fields',
        string='Measure Field',
        domain="[('model_id', '=', model_id), ('ttype', 'in', ['integer', 'float', 'monetary'])]",
    )
    aggregate = fields.Selection(AGGREGATE_FUNCTIONS, default='count')
    group_by_field_id = fields.Many2one(
        'ir.model.fields',
        string='Group By',
        domain="[('model_id', '=', model_id)]",
    )
    group_by_interval = fields.Selection(GROUP_INTERVALS, default='month')
    sort_field_id = fields.Many2one(
        'ir.model.fields',
        string='Sort Field',
        domain="[('model_id', '=', model_id)]",
    )
    sort_order = fields.Selection([('asc', 'Ascending'), ('desc', 'Descending')], default='desc')
    record_limit = fields.Integer(default=10, string='Limit')
    list_field_ids = fields.Many2many(
        'ir.model.fields',
        'adb_dashboard_item_list_field_rel',
        'item_id',
        'field_id',
        string='List Columns',
        domain="[('model_id', '=', model_id)]",
    )
    tile_icon = fields.Char(default='fa-bar-chart')
    tile_color = fields.Char(default='#ffffff')
    tile_bg_color = fields.Char(default='#3b82f6', string='Background Color')
    chart_colors = fields.Char(default=lambda self: json.dumps(DEFAULT_COLORS))
    show_legend = fields.Boolean(default=True)
    show_data_labels = fields.Boolean(default=False)
    compare_previous = fields.Boolean(
        string='Compare Previous Period',
        help='Show percentage change vs the previous equivalent period.',
    )
    target_value = fields.Float(string='Target Value')
    info_text = fields.Text(string='Description')
    default_layout = fields.Char(
        default='{"x": 0, "y": 0, "w": 4, "h": 3}',
        string='Default Layout',
    )
    todo_ids = fields.One2many('adb.dashboard.todo', 'item_id', string='To-Do Items')
    company_id = fields.Many2one(related='board_id.company_id', store=True)

    @api.constrains('item_type', 'model_id')
    def _check_model_required(self):
        for item in self:
            if item.item_type != 'todo' and not item.model_id:
                raise ValidationError(_('Data model is required for %s items.') % item.item_type)

    @api.constrains('date_from', 'date_to', 'date_filter')
    def _check_item_dates(self):
        for item in self:
            if item.date_filter == 'custom' and item.date_from and item.date_to:
                if item.date_from > item.date_to:
                    raise ValidationError(_('Item start date must be before end date.'))

    @api.onchange('model_id')
    def _onchange_model_id(self):
        self.domain = '[]'
        self.date_field_id = False
        self.measure_field_id = False
        self.group_by_field_id = False
        self.sort_field_id = False
        self.list_field_ids = [(5, 0, 0)]

    def _get_domain(self, extra_domain=None):
        self.ensure_one()
        domain = safe_eval(self.domain or '[]')
        if extra_domain:
            domain = domain + extra_domain
        if self.company_id:
            model = self.env[self.model_name]
            if 'company_id' in model._fields:
                domain.append(('company_id', 'in', [False, self.company_id.id]))
        return domain

    def _get_date_domain(self, date_from, date_to):
        self.ensure_one()
        if not self.date_field_id:
            return []
        field_name = self.date_field_id.name
        domain = []
        if date_from:
            val_from = date_from
            if self.date_field_id.ttype == 'date':
                val_from = date_from.date() if hasattr(date_from, 'date') else date_from
            domain.append((field_name, '>=', val_from))
        if date_to:
            val_to = date_to
            if self.date_field_id.ttype == 'date':
                val_to = date_to.date() if hasattr(date_to, 'date') else date_to
            domain.append((field_name, '<=', val_to))
        return domain

    def _resolve_date_range(self, board_date_from, board_date_to, board_date_filter,
                            board_custom_from=None, board_custom_to=None):
        """Return (date_from, date_to, filter_key, filter_label) for this item."""
        self.ensure_one()
        selection = self.date_filter or 'board'
        if selection == 'board':
            return (
                board_date_from,
                board_date_to,
                board_date_filter,
                get_date_filter_label(board_date_filter),
            )
        custom_from = self.date_from if selection == 'custom' else None
        custom_to = self.date_to if selection == 'custom' else None
        date_from, date_to = get_date_range(self.env, selection, custom_from, custom_to)
        return date_from, date_to, selection, get_date_filter_label(selection)

    def _aggregate_label(self):
        return dict(AGGREGATE_FUNCTIONS).get(self.aggregate, 'Count')

    def _read_group_spec(self):
        self.ensure_one()
        if not self.group_by_field_id:
            return []
        gb = self.group_by_field_id.name
        if self.group_by_field_id.ttype in ('date', 'datetime'):
            gb = '%s:%s' % (gb, self.group_by_interval or 'month')
        return [gb]

    def _measure_spec(self):
        self.ensure_one()
        if self.aggregate == 'count':
            return '__count'
        if not self.measure_field_id:
            return '__count'
        return '%s:%s' % (self.measure_field_id.name, self.aggregate)

    def _orderby_spec(self):
        self.ensure_one()
        if self.aggregate == 'count' or not self.measure_field_id:
            return '__count %s' % self.sort_order
        return '%s %s' % (self.measure_field_id.name, self.sort_order)

    def _fetch_chart_data(self, date_from, date_to):
        self.ensure_one()
        model = self.env[self.model_name]
        domain = self._get_domain(self._get_date_domain(date_from, date_to))
        groupby = self._read_group_spec()
        measure = self._measure_spec()
        if not groupby:
            value = model.search_count(domain) if self.aggregate == 'count' and not self.measure_field_id else \
                model.read_group(domain, [measure], [], lazy=False)[0].get(measure.split(':')[0], 0)
            return {
                'labels': [self.name],
                'datasets': [{'label': self._aggregate_label(), 'data': [value]}],
            }
        order = self._orderby_spec()
        groups = model.read_group(domain, [measure], groupby, orderby=order, limit=self.record_limit, lazy=False)
        labels = []
        values = []
        measure_key = measure.split(':')[0] if ':' in measure else measure
        for group in groups:
            label = group.get(groupby[0])
            if isinstance(label, tuple):
                label = label[1] or label[0]
            labels.append(str(label) if label not in (False, None) else _('Undefined'))
            values.append(group.get(measure_key, group.get('__count', 0)) or 0)
        try:
            colors = json.loads(self.chart_colors or '[]')
        except json.JSONDecodeError:
            colors = DEFAULT_COLORS
        if self.item_type in ('pie_chart', 'doughnut_chart', 'polar_area', 'funnel_chart'):
            bg = [colors[i % len(colors)] for i in range(len(values))]
            return {
                'labels': labels,
                'datasets': [{'label': self._aggregate_label(), 'data': values, 'backgroundColor': bg}],
            }
        return {
            'labels': labels,
            'datasets': [{
                'label': self._aggregate_label(),
                'data': values,
                'backgroundColor': colors[0],
                'borderColor': colors[0],
                'fill': self.item_type == 'area_chart',
            }],
        }

    def _fetch_tile_data(self, date_from, date_to):
        self.ensure_one()
        model = self.env[self.model_name]
        domain = self._get_domain(self._get_date_domain(date_from, date_to))
        measure = self._measure_spec()
        if self.aggregate == 'count' and not self.measure_field_id:
            value = model.search_count(domain)
        else:
            groups = model.read_group(domain, [measure], [], lazy=False)
            value = groups[0].get(measure.split(':')[0], 0) if groups else 0
        result = {
            'value': value,
            'label': self._aggregate_label(),
            'target': self.target_value or 0,
            'icon': self.tile_icon or 'fa-bar-chart',
            'color': self.tile_color or '#ffffff',
            'bg_color': self.tile_bg_color or '#3b82f6',
        }
        if self.compare_previous and date_from and date_to:
            delta = date_to - date_from
            prev_end = date_from
            prev_start = date_from - delta
            prev_domain = self._get_domain(self._get_date_domain(prev_start, prev_end))
            if self.aggregate == 'count' and not self.measure_field_id:
                prev_value = model.search_count(prev_domain)
            else:
                prev_groups = model.read_group(prev_domain, [measure], [], lazy=False)
                prev_value = prev_groups[0].get(measure.split(':')[0], 0) if prev_groups else 0
            if prev_value:
                result['change_pct'] = round((value - prev_value) / prev_value * 100, 1)
            else:
                result['change_pct'] = 100.0 if value else 0.0
        return result

    def _fetch_list_data(self, date_from, date_to):
        self.ensure_one()
        model = self.env[self.model_name]
        domain = self._get_domain(self._get_date_domain(date_from, date_to))
        fields_list = self.list_field_ids.mapped('name') or ['display_name']
        order = '%s %s' % (self.sort_field_id.name, self.sort_order) if self.sort_field_id else 'id desc'
        records = model.search_read(domain, fields_list, limit=self.record_limit, order=order)
        columns = []
        for field in self.list_field_ids:
            columns.append({'name': field.name, 'label': field.field_description})
        if not columns:
            columns = [{'name': 'display_name', 'label': _('Name')}]
        rows = []
        for rec in records:
            row = {}
            for col in columns:
                val = rec.get(col['name'])
                if isinstance(val, tuple):
                    val = val[1]
                row[col['name']] = val
            rows.append(row)
        return {'columns': columns, 'rows': rows}

    def _fetch_todo_data(self):
        self.ensure_one()
        return {
            'items': [{
                'id': todo.id,
                'name': todo.name,
                'done': todo.done,
                'sequence': todo.sequence,
            } for todo in self.todo_ids.sorted('sequence')],
        }

    def get_item_payload(self, board_date_from=None, board_date_to=None, board_date_filter=None,
                         board_custom_from=None, board_custom_to=None):
        self.ensure_one()
        date_from, date_to, filter_key, filter_label = self._resolve_date_range(
            board_date_from, board_date_to, board_date_filter,
            board_custom_from, board_custom_to,
        )
        date_range_label = self._format_item_range_label(date_from, date_to, filter_key)
        payload = {
            'id': self.id,
            'name': self.name,
            'type': self.item_type,
            'info': self.info_text or '',
            'show_legend': self.show_legend,
            'show_data_labels': self.show_data_labels,
            'layout': self._get_layout(),
            'date_filter': self.date_filter or 'board',
            'date_filter_key': filter_key,
            'date_filter_label': filter_label,
            'date_range_label': date_range_label,
            'uses_own_filter': (self.date_filter or 'board') != 'board',
            'date_field': self.date_field_id.name if self.date_field_id else False,
        }
        if self.item_type == 'tile':
            payload['data'] = self._fetch_tile_data(date_from, date_to)
        elif self.item_type in CHART_TYPES:
            payload['data'] = self._fetch_chart_data(date_from, date_to)
            payload['chart_type'] = self._chart_js_type()
        elif self.item_type == 'list_view':
            payload['data'] = self._fetch_list_data(date_from, date_to)
        elif self.item_type == 'todo':
            payload['data'] = self._fetch_todo_data()
        if self.model_id:
            payload['model'] = self.model_name
            payload['domain'] = self._get_domain(self._get_date_domain(date_from, date_to))
        return payload

    def _format_item_range_label(self, date_from, date_to, selection):
        if selection == 'all':
            return 'All Time'
        if date_from and date_to:
            return '%s — %s' % (
                format_date_display(self.env, date_from),
                format_date_display(self.env, date_to),
            )
        if date_from:
            return 'From %s' % format_date_display(self.env, date_from)
        if date_to:
            return 'Until %s' % format_date_display(self.env, date_to)
        return get_date_filter_label(selection)

    @api.model
    def set_item_date_filter(self, item_id, date_filter, date_from=None, date_to=None):
        """Update item date filter from the dashboard UI."""
        item = self.browse(item_id)
        if not item.exists():
            return False
        vals = {'date_filter': date_filter or 'board'}
        if date_filter == 'custom':
            vals['date_from'] = _parse_custom_datetime(date_from, end_of_day=False)
            vals['date_to'] = _parse_custom_datetime(date_to, end_of_day=True)
        elif date_filter == 'board':
            vals['date_from'] = False
            vals['date_to'] = False
        item.write(vals)
        return True

    def _chart_js_type(self):
        mapping = {
            'line_chart': 'line',
            'bar_chart': 'bar',
            'horizontal_bar': 'bar',
            'area_chart': 'line',
            'pie_chart': 'pie',
            'doughnut_chart': 'doughnut',
            'polar_area': 'polarArea',
            'radar_chart': 'radar',
            'scatter_chart': 'scatter',
            'funnel_chart': 'bar',
        }
        return mapping.get(self.item_type, 'bar')

    def _get_layout(self):
        self.ensure_one()
        try:
            grid = json.loads(self.board_id.grid_config or '{}')
            if str(self.id) in grid:
                return grid[str(self.id)]
        except json.JSONDecodeError:
            pass
        try:
            return json.loads(self.default_layout or '{}')
        except json.JSONDecodeError:
            return {'x': 0, 'y': 0, 'w': 4, 'h': 3}

    def action_open_records(self):
        self.ensure_one()
        if not self.model_id:
            raise UserError(_('No model configured for this item.'))
        board = self.board_id
        board_from, board_to = get_date_range(
            self.env, board.date_filter, board.date_from, board.date_to,
        )
        date_from, date_to, _, _ = self._resolve_date_range(
            board_from, board_to, board.date_filter, board.date_from, board.date_to,
        )
        domain = self._get_domain(self._get_date_domain(date_from, date_to))
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'res_model': self.model_name,
            'view_mode': 'list,form',
            'domain': domain,
        }

    def _export_data(self):
        self.ensure_one()
        return {
            'export_id': self.id,
            'name': self.name,
            'sequence': self.sequence,
            'item_type': self.item_type,
            'model': self.model_name,
            'domain': self.domain,
            'date_field': self.date_field_id.name if self.date_field_id else False,
            'date_filter': self.date_filter or 'board',
            'date_from': fields.Datetime.to_string(self.date_from) if self.date_from else False,
            'date_to': fields.Datetime.to_string(self.date_to) if self.date_to else False,
            'measure_field': self.measure_field_id.name if self.measure_field_id else False,
            'aggregate': self.aggregate,
            'group_by_field': self.group_by_field_id.name if self.group_by_field_id else False,
            'group_by_interval': self.group_by_interval,
            'sort_field': self.sort_field_id.name if self.sort_field_id else False,
            'sort_order': self.sort_order,
            'record_limit': self.record_limit,
            'list_fields': self.list_field_ids.mapped('name'),
            'tile_icon': self.tile_icon,
            'tile_color': self.tile_color,
            'tile_bg_color': self.tile_bg_color,
            'chart_colors': self.chart_colors,
            'show_legend': self.show_legend,
            'show_data_labels': self.show_data_labels,
            'compare_previous': self.compare_previous,
            'target_value': self.target_value,
            'info_text': self.info_text,
            'default_layout': self.default_layout,
            'todos': [{'name': t.name, 'done': t.done, 'sequence': t.sequence} for t in self.todo_ids],
        }

    @api.model
    def import_item_data(self, board, data):
        model = self.env['ir.model'].search([('model', '=', data.get('model'))], limit=1) if data.get('model') else False

        def _field(model_rec, fname):
            if not model_rec or not fname:
                return False
            return self.env['ir.model.fields'].search([
                ('model_id', '=', model_rec.id),
                ('name', '=', fname),
            ], limit=1)

        item = self.create({
            'board_id': board.id,
            'name': data.get('name', 'Item'),
            'sequence': data.get('sequence', 10),
            'item_type': data.get('item_type', 'tile'),
            'model_id': model.id if model else False,
            'domain': data.get('domain', '[]'),
            'date_field_id': _field(model, data.get('date_field')).id if data.get('date_field') else False,
            'date_filter': data.get('date_filter', 'board'),
            'date_from': data.get('date_from'),
            'date_to': data.get('date_to'),
            'measure_field_id': _field(model, data.get('measure_field')).id if data.get('measure_field') else False,
            'aggregate': data.get('aggregate', 'count'),
            'group_by_field_id': _field(model, data.get('group_by_field')).id if data.get('group_by_field') else False,
            'group_by_interval': data.get('group_by_interval', 'month'),
            'sort_field_id': _field(model, data.get('sort_field')).id if data.get('sort_field') else False,
            'sort_order': data.get('sort_order', 'desc'),
            'record_limit': data.get('record_limit', 10),
            'tile_icon': data.get('tile_icon'),
            'tile_color': data.get('tile_color'),
            'tile_bg_color': data.get('tile_bg_color'),
            'chart_colors': data.get('chart_colors'),
            'show_legend': data.get('show_legend', True),
            'show_data_labels': data.get('show_data_labels', False),
            'compare_previous': data.get('compare_previous', False),
            'target_value': data.get('target_value', 0),
            'info_text': data.get('info_text'),
            'default_layout': data.get('default_layout', '{"x": 0, "y": 0, "w": 4, "h": 3}'),
        })
        if data.get('list_fields') and model:
            fields_rec = self.env['ir.model.fields'].search([
                ('model_id', '=', model.id),
                ('name', 'in', data['list_fields']),
            ])
            item.list_field_ids = [(6, 0, fields_rec.ids)]
        for todo in data.get('todos', []):
            self.env['adb.dashboard.todo'].create({
                'item_id': item.id,
                'name': todo.get('name', 'Task'),
                'done': todo.get('done', False),
                'sequence': todo.get('sequence', 10),
            })
        return item

    @api.model
    def toggle_todo(self, todo_id):
        todo = self.env['adb.dashboard.todo'].browse(todo_id)
        if todo.exists():
            todo.done = not todo.done
        return todo.done

    @api.model
    def add_todo(self, item_id, name):
        return self.env['adb.dashboard.todo'].create({
            'item_id': item_id,
            'name': name,
        }).id

    @api.model
    def remove_todo(self, todo_id):
        todo = self.env['adb.dashboard.todo'].browse(todo_id)
        if todo.exists():
            todo.unlink()
        return True
