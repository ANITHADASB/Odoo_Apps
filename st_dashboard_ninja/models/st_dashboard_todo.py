# -*- coding: utf-8 -*-
from odoo import fields, models


class StDashboardTodo(models.Model):
    _name = 'st.dashboard.todo'
    _description = 'ST Dashboard To-Do Item'
    _order = 'sequence, id'

    item_id = fields.Many2one('st.dashboard.item', required=True, ondelete='cascade')
    name = fields.Char(required=True)
    done = fields.Boolean(default=False)
    sequence = fields.Integer(default=10)
