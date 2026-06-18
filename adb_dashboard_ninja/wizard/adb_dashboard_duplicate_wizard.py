# -*- coding: utf-8 -*-
import json

from odoo import fields, models


class StDashboardDuplicateWizard(models.TransientModel):
    _name = 'adb.dashboard.duplicate.wizard'
    _description = 'Duplicate Dashboard Wizard'

    board_id = fields.Many2one('adb.dashboard.board', required=True)
    new_name = fields.Char(required=True)
    new_menu_name = fields.Char(required=True)
    copy_items = fields.Boolean(default=True)

    def action_duplicate(self):
        self.ensure_one()
        board = self.board_id
        new_board = board.copy({
            'name': self.new_name,
            'menu_name': self.new_menu_name,
            'menu_id': False,
            'client_action_id': False,
            'item_ids': [(6, 0, [])],
            'grid_config': '{}',
        })
        if self.copy_items:
            id_map = {}
            for item in board.item_ids:
                new_item = item.copy({'board_id': new_board.id})
                id_map[str(item.id)] = new_item.id
            if board.grid_config and id_map:
                try:
                    grid = json.loads(board.grid_config)
                    new_grid = {str(id_map.get(k, k)): v for k, v in grid.items()}
                    new_board.grid_config = json.dumps(new_grid)
                except (json.JSONDecodeError, TypeError):
                    pass
        return new_board.action_open_dashboard()
