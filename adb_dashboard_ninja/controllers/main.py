# -*- coding: utf-8 -*-
import json

from odoo import http
from odoo.http import content_disposition, request


class StDashboardController(http.Controller):

    @http.route('/adb_dashboard/export/<int:board_id>', type='http', auth='user')
    def export_dashboard(self, board_id, **kwargs):
        board = request.env['adb.dashboard.board'].browse(board_id)
        if not board.exists():
            return request.not_found()
        board.check_access('read')
        data = board._export_data()
        content = json.dumps(data, indent=2, default=str)
        filename = 'adb_dashboard_%s.json' % board.id
        return request.make_response(
            content,
            headers=[
                ('Content-Type', 'application/json'),
                ('Content-Disposition', content_disposition(filename)),
            ],
        )
