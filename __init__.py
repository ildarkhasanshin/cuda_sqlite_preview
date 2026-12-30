import os
import sqlite3
from cudatext import *

from cudax_lib import get_translation
_ = get_translation(__file__)

plug_path = os.path.dirname(os.path.abspath(__file__))
plug_name = os.path.basename(plug_path)
fn_config = os.path.join(app_path(APP_DIR_SETTINGS), 'plugins.ini')
ini_section = plug_name.replace('cuda_', '')

class Command:
	opts_def = dict(
		file_exts = 'sqlite,sqlite3,db,db3,sl3',
		limit = '10'
	)

	def __init__(self):
		self.opts = self.load_opts()

	def on_open_pre(self, ed_self, fn):
		if os.path.splitext(fn)[1][1:].lower() in self.opts['file_exts'].split(','):
			self.run(fn)

			return False

	def load_opts(self):
		data = dict()
		for key in self.opts_def:
			data[key] = ini_read(fn_config, ini_section, key, self.opts_def[key])

		return data

	def save_opts(self):
		for key in self.opts:
			ini_write(fn_config, ini_section, key, self.opts[key])

	def config(self):
		self.save_opts()
		file_open(fn_config)
		lines = [ed.get_text_line(i) for i in range(ed.get_line_count())]
		try:
			index = lines.index('[' + ini_section + ']')
			ed.set_caret(0, index)
		except:
			pass

	def run(self, fn):
		with sqlite3.connect(f"file:{fn}?mode=ro", uri=True) as conn:
			conn.row_factory = sqlite3.Row
			cursor = conn.cursor()

			cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
			tables = [row['name'] for row in cursor.fetchall()]

			if not tables:
				msg_status(_("[SQLite Preview] there are no tables in the database"))
				return

			res = ''
			for table in tables:
				res += '[' + table + ']' + "\n"

				cursor.execute(f"PRAGMA table_info('{table}')")
				columns = [col['name'] for col in cursor.fetchall()]
				res += " | ".join(columns) + "\n"

				cursor.execute(f"SELECT * FROM '{table}' LIMIT ?", (self.opts['limit'],))
				rows = cursor.fetchall()

				if not rows:
					res += '(' + _('empty') + ')' + "\n\n"
				else:
					for row in rows:
						res += ' | '.join(str(val) for val in row) + "\n"
					res += "\n"

			file_open('')
			ed.set_prop(PROP_WRAP, False)
			ed.set_text_all(res)
