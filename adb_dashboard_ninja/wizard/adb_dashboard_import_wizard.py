# -*- coding: utf-8 -*-
import base64
import json

from odoo import _, fields, models
from odoo.exceptions import UserError


class StDashboardImportWizard(models.TransientModel):
    _name = 'adb.dashboard.import.wizard'
    _description = 'Import Dashboard Wizard'

    file_data = fields.Binary(required=True)
    file_name = fields.Char()
    menu_name = fields.Char(required=True)
    parent_menu_id = fields.Many2one('ir.ui.menu', string='Parent Menu')

    def action_import(self):
        self.ensure_one()
        if not self.file_data:
            raise UserError(_('Please upload a dashboard export file.'))
        try:
            content = base64.b64decode(self.file_data).decode('utf-8')
            data = json.loads(content)
        except (ValueError, json.JSONDecodeError) as exc:
            raise UserError(_('Invalid dashboard file: %s') % exc) from exc
        board = self.env['adb.dashboard.board'].import_board_data(
            data,
            menu_name=self.menu_name,
            parent_menu_id=self.parent_menu_id.id if self.parent_menu_id else False,
        )
        return board.action_open_dashboard()
