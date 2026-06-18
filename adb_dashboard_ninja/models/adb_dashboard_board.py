# -*- coding: utf-8 -*-
import json

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .st_date_filter import (
    DATE_FILTER_SELECTION,
    ITEM_DATE_FILTER_SELECTION,
    get_date_filter_label,
    get_date_range,
    format_date_display,
    _parse_custom_datetime,
)


class StDashboardBoard(models.Model):
    _name = 'adb.dashboard.board'
    _description = 'ST Dashboard Board'
    _order = 'sequence, name'

    name = fields.Char(required=True)
    menu_name = fields.Char(string='Menu Label', required=True)
    parent_menu_id = fields.Many2one(
        'ir.ui.menu',
        string='Parent Menu',
        domain="[('parent_id', '=', False)]",
        help='Top-level menu under which this dashboard appears.',
    )
    menu_id = fields.Many2one('ir.ui.menu', copy=False)
    client_action_id = fields.Many2one('ir.actions.client', copy=False)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(default=10)
    group_ids = fields.Many2many('res.groups', string='Allowed Groups')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    date_filter = fields.Selection(DATE_FILTER_SELECTION, default='this_month', required=True)
    date_from = fields.Datetime(string='Custom Start')
    date_to = fields.Datetime(string='Custom End')
    grid_config = fields.Text(string='Layout Configuration', default='{}')
    refresh_interval = fields.Selection([
        ('0', 'Manual'),
        ('15000', '15 Seconds'),
        ('30000', '30 Seconds'),
        ('60000', '1 Minute'),
        ('120000', '2 Minutes'),
        ('300000', '5 Minutes'),
        ('600000', '10 Minutes'),
    ], default='60000', string='Auto Refresh')
    theme = fields.Selection([
        ('light', 'Light'),
        ('dark', 'Dark'),
        ('ocean', 'Ocean Blue'),
        ('corporate', 'Corporate'),
        ('sunset', 'Sunset'),
    ], default='light')
    edit_mode = fields.Boolean(string='Layout Edit Mode', default=False)
    item_ids = fields.One2many('adb.dashboard.item', 'board_id', string='Dashboard Items')
    item_count = fields.Integer(compute='_compute_item_count')
    description = fields.Text()

    @api.depends('item_ids')
    def _compute_item_count(self):
        for board in self:
            board.item_count = len(board.item_ids)

    @api.constrains('date_from', 'date_to')
    def _check_custom_dates(self):
        for board in self:
            if board.date_filter == 'custom' and board.date_from and board.date_to:
                if board.date_from > board.date_to:
                    raise ValidationError(_('Start date must be before end date.'))

    @api.model_create_multi
    def create(self, vals_list):
        boards = super().create(vals_list)
        for board in boards:
            board._create_menu_and_action()
        return boards

    def write(self, vals):
        res = super().write(vals)
        menu_fields = {'menu_name', 'parent_menu_id', 'active', 'group_ids', 'sequence'}
        if menu_fields & set(vals.keys()):
            for board in self:
                board._sync_menu()
        return res

    def unlink(self):
        menus = self.mapped('menu_id')
        actions = self.mapped('client_action_id')
        res = super().unlink()
        menus.sudo().unlink()
        actions.sudo().unlink()
        return res

    def _create_menu_and_action(self):
        self.ensure_one()
        if not self.parent_menu_id:
            root = self.env.ref('adb_dashboard_ninja.adb_dashboard_root_menu', raise_if_not_found=False)
            self.parent_menu_id = root
        action = self.env['ir.actions.client'].sudo().create({
            'name': self.menu_name,
            'tag': 'adb_dashboard_ninja',
            'params': {'board_id': self.id},
        })
        menu = self.env['ir.ui.menu'].sudo().create({
            'name': self.menu_name,
            'parent_id': self.parent_menu_id.id,
            'action': 'ir.actions.client,%d' % action.id,
            'sequence': self.sequence,
            'groups_id': [(6, 0, self.group_ids.ids)] if self.group_ids else False,
            'active': self.active,
        })
        self.sudo().write({
            'client_action_id': action.id,
            'menu_id': menu.id,
        })

    def _sync_menu(self):
        self.ensure_one()
        if not self.menu_id or not self.client_action_id:
            self._create_menu_and_action()
            return
        self.menu_id.sudo().write({
            'name': self.menu_name,
            'parent_id': self.parent_menu_id.id,
            'sequence': self.sequence,
            'groups_id': [(6, 0, self.group_ids.ids)] if self.group_ids else [(5, 0, 0)],
            'active': self.active,
        })
        self.client_action_id.sudo().write({'name': self.menu_name})

    def action_open_dashboard(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'adb_dashboard_ninja',
            'params': {'board_id': self.id},
        }

    def action_duplicate_board(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Duplicate Dashboard'),
            'res_model': 'adb.dashboard.duplicate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_board_id': self.id},
        }

    def _export_data(self):
        self.ensure_one()
        return {
            'version': '1.0',
            'board': {
                'name': self.name,
                'description': self.description or '',
                'date_filter': self.date_filter,
                'refresh_interval': self.refresh_interval,
                'theme': self.theme,
                'grid_config': self.grid_config or '{}',
            },
            'items': [item._export_data() for item in self.item_ids],
        }

    @api.model
    def import_board_data(self, data, menu_name=None, parent_menu_id=None):
        board_vals = data.get('board', {})
        board = self.create({
            'name': board_vals.get('name', 'Imported Dashboard'),
            'menu_name': menu_name or board_vals.get('name', 'Imported Dashboard'),
            'parent_menu_id': parent_menu_id,
            'description': board_vals.get('description'),
            'date_filter': board_vals.get('date_filter', 'this_month'),
            'refresh_interval': board_vals.get('refresh_interval', '60000'),
            'theme': board_vals.get('theme', 'light'),
            'grid_config': board_vals.get('grid_config', '{}'),
        })
        item_model = self.env['adb.dashboard.item']
        id_map = {}
        for item_data in data.get('items', []):
            new_item = item_model.import_item_data(board, item_data)
            old_id = item_data.get('export_id')
            if old_id:
                id_map[str(old_id)] = new_item.id
        if id_map and board.grid_config:
            try:
                grid = json.loads(board.grid_config)
                new_grid = {}
                for key, layout in grid.items():
                    new_key = id_map.get(str(key), key)
                    new_grid[str(new_key)] = layout
                board.grid_config = json.dumps(new_grid)
            except (json.JSONDecodeError, TypeError):
                pass
        return board

    def get_dashboard_config(self, date_filter=None, date_from=None, date_to=None):
        """Return full dashboard configuration for the frontend."""
        self.ensure_one()
        selection = date_filter if date_filter is not None else self.date_filter
        d_from = date_from if date_from is not None else self.date_from
        d_to = date_to if date_to is not None else self.date_to
        if selection == 'custom':
            d_from = _parse_custom_datetime(d_from, end_of_day=False) if d_from else self.date_from
            d_to = _parse_custom_datetime(d_to, end_of_day=True) if d_to else self.date_to
        range_start, range_end = get_date_range(self.env, selection, d_from, d_to)
        items = []
        for item in self.item_ids.sorted('sequence'):
            items.append(item.get_item_payload(
                board_date_from=range_start,
                board_date_to=range_end,
                board_date_filter=selection,
                board_custom_from=d_from,
                board_custom_to=d_to,
            ))
        try:
            grid = json.loads(self.grid_config or '{}')
        except json.JSONDecodeError:
            grid = {}
        date_range_label = self._format_range_label(range_start, range_end, selection)
        return {
            'board_id': self.id,
            'name': self.name,
            'theme': self.theme,
            'refresh_interval': int(self.refresh_interval or 0),
            'edit_mode': self.edit_mode,
            'date_filter': selection,
            'date_filter_label': get_date_filter_label(selection),
            'date_from': fields.Datetime.to_string(range_start) if range_start else False,
            'date_to': fields.Datetime.to_string(range_end) if range_end else False,
            'date_range_label': date_range_label,
            'custom_date_from': fields.Date.to_string(d_from.date()) if d_from and selection == 'custom' else False,
            'custom_date_to': fields.Date.to_string(d_to.date()) if d_to and selection == 'custom' else False,
            'date_filters': [{'key': k, 'label': lbl} for k, lbl in DATE_FILTER_SELECTION],
            'item_date_filters': [{'key': k, 'label': lbl} for k, lbl in ITEM_DATE_FILTER_SELECTION],
            'grid_config': grid,
            'items': items,
        }

    def _format_range_label(self, date_from, date_to, selection):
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

    def save_grid_config(self, grid_config):
        self.ensure_one()
        self.sudo().write({'grid_config': json.dumps(grid_config)})
