import os
from bisect import bisect_left, bisect_right
import sublime, sublime_plugin

def package_name():
	# The folder this plugin was installed in, usually "ASPComment" but it can
	# differ for manual installs (e.g. "ASPComment-main" from a GitHub zip).
	# Package Control's zipped installs load from "ASPComment.sublime-package".
	name = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
	if name.endswith('.sublime-package'):
		name = name[:-len('.sublime-package')]
	return name

# Work this out once, while the plugin is loading: on Sublime Text 2 __file__
# is relative to the folder Sublime is in at that moment, so it can't be
# resolved correctly later.
PACKAGE_NAME = package_name()

def settings():
	# Load lazily: in ST3+ settings aren't available at import time.
	return sublime.load_settings('ASPComment.sublime-settings')

def read_options():
	# Read the settings once per command, rather than once per line
	s = settings()
	return {
		"allow_double_comments": bool(s.get("allow_double_comments")),
		"comment_empty_lines": bool(s.get("comment_empty_lines")),
		"comment_after_indent": bool(s.get("comment_after_indent")),
	}

def is_line_uncommented(line, options):
	# A line is uncommented if it doesn't start with a single quote. Empty
	# lines only count when empty lines are commented.
	if check_first_char(line, "'"):
		return False

	return len(line.lstrip()) > 0 or options["comment_empty_lines"]

def check_first_char(line, char):
	# Whether the first non-whitespace character of line is char
	return line.lstrip().startswith(char)

def indent_length(line):
	return len(line) - len(line.lstrip())

def can_add_comment(line, options):
	# IF the first character isn't a single quote OR double quotes are allowed
	# AND the line is not empty or empty lines are allowed
	# THEN the line can be commented.
	return ((not check_first_char(line, "'") or options["allow_double_comments"]) and
		(len(line.lstrip()) > 0 or options["comment_empty_lines"]))

def add_comment_to_region(view, edit, region, edits, options):
	# Comment out the text in region (a line or the end of one) by inserting a
	# single quote, rather than replacing the text, so the rest of the line is
	# untouched. Each edit is recorded in edits for restore_selections.
	text = view.substr(region)

	if can_add_comment(text, options):
		if options["comment_after_indent"]:
			# preserve indentation by adding quote between leading whitespace
			# and rest of line
			point = region.begin() + indent_length(text)
		else:
			point = region.begin()

		view.insert(edit, point, "'")
		edits.append((point, 1))

def remove_comment_from_region(view, edit, region, edits, options):
	# IF the first non-whitespace character is a single quote
	# THEN remove it
	text = view.substr(region)

	if check_first_char(text, "'"):
		point = region.begin() + indent_length(text)
		view.erase(edit, sublime.Region(point, point + 1))
		edits.append((point, -1))

def moved_point(point, inserts, erases, is_cursor):
	# Where an original position ends up after the edits. inserts and erases
	# are the sorted original positions of the inserted and removed quotes
	# (edits are made from the end of the file backwards, so every recorded
	# position is an original one). A quote inserted exactly at a cursor goes
	# before the cursor. A quote inserted exactly where a selection starts goes
	# inside the selection, and one inserted exactly where it ends stays
	# outside it.
	if is_cursor:
		before = bisect_right(inserts, point)
	else:
		before = bisect_left(inserts, point)

	return point + before - bisect_left(erases, point)

def restore_selections(view, original, edits):
	# Put each cursor and selection back over the same text. Left to itself,
	# Sublime pushes a selection's start past a quote inserted where it starts,
	# so the first line's quote would end up outside the selection and the
	# others inside it.
	if not edits:
		return

	# Sorted once, so each position is found with a binary search. This keeps
	# commands fast even with thousands of cursors.
	inserts = sorted(position for position, change in edits if change > 0)
	erases = sorted(position for position, change in edits if change < 0)
	regions = []

	for region in original:
		if region.empty():
			a = b = moved_point(region.a, inserts, erases, True)
		else:
			begin = moved_point(region.begin(), inserts, erases, False)
			end = moved_point(region.end(), inserts, erases, False)
			# Keep the selection's direction (which end the cursor is on)
			a, b = (begin, end) if region.a <= region.b else (end, begin)

		regions.append(sublime.Region(a, b))

	view.sel().clear()

	for region in regions:
		view.sel().add(region)

def trim_end(view, region):
	# A multi-line selection that ends at column 0 (e.g. after Shift+Down)
	# doesn't include the line it ends on.
	begin, end = region.begin(), region.end()
	row, col = view.rowcol(end)

	if col == 0 and row > view.rowcol(begin)[0]:
		end -= 1

	return sublime.Region(begin, end)

def selected_blocks(view):
	# Expand each selection to the whole lines it touches (an empty selection
	# is the cursor's line) and merge blocks that overlap, so a line touched
	# by several selections is only handled once.
	blocks = []

	for region in view.sel():
		region = trim_end(view, region)
		block = sublime.Region(view.line(region.begin()).begin(), view.line(region.end()).end())

		if blocks and block.begin() <= blocks[-1].end():
			blocks[-1] = blocks[-1].cover(block)
		else:
			blocks.append(block)

	return blocks

def selected_lines(view):
	# Every line touched by the selections, last first. Editing from the end of
	# the file backwards keeps the positions of earlier lines valid.
	lines = []

	for block in selected_blocks(view):
		lines.extend(view.lines(block))

	return reversed(lines)

class AspCommentAddCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		original, edits = list(self.view.sel()), []

		options = read_options()

		# Add a single quote in front of each selected line
		for line in selected_lines(self.view):
			add_comment_to_region(self.view, edit, line, edits, options)

		restore_selections(self.view, original, edits)



class AspCommentRemoveCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		original, edits = list(self.view.sel()), []

		options = read_options()

		# Remove the single quote in front of each selected line, if it has one
		for line in selected_lines(self.view):
			remove_comment_from_region(self.view, edit, line, edits, options)

		restore_selections(self.view, original, edits)



class AspCommentToggleCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		view = self.view
		original, edits = list(view.sel()), []
		options = read_options()

		for block in reversed(selected_blocks(view)):
			lines = view.lines(block)

			# If any line is uncommented, comment the whole block; otherwise
			# remove the comments.
			if any(is_line_uncommented(view.substr(line), options) for line in lines):
				toggle = add_comment_to_region
			else:
				toggle = remove_comment_from_region

			for line in reversed(lines):
				toggle(view, edit, line, edits, options)

		restore_selections(view, original, edits)



class AspCommentEditSettingsCommand(sublime_plugin.WindowCommand):
	# Open the package's default settings or key bindings next to the user's
	# own file. Sublime Text 3 build 3124 and later have edit_settings, which
	# shows both side by side; older builds (and Sublime Text 2) get the two
	# files in ordinary tabs instead.
	def run(self, kind="settings"):
		if kind == "key_bindings":
			platform = {"windows": "Windows", "osx": "OSX", "linux": "Linux"}[sublime.platform()]
			name = "Default (%s).sublime-keymap" % platform
			template = "[\n\t$0\n]\n"
		else:
			name = "ASPComment.sublime-settings"
			template = "{\n\t$0\n}\n"

		try:
			build = int(sublime.version())
		except ValueError:
			build = 0

		if build >= 3124:
			self.window.run_command("edit_settings", {
				"base_file": "${packages}/%s/%s" % (PACKAGE_NAME, name),
				"default": template
			})
		else:
			for folder in (PACKAGE_NAME, "User"):
				self.window.run_command("open_file", {"file": "${packages}/%s/%s" % (folder, name)})



class AspCommentAddCommentAtSelectionCommand(sublime_plugin.TextCommand):
	# Comment out from the start of each selection to the end of its line, and
	# any further lines the selection covers. With a column (box) selection this
	# comments out the end of each line at the same column. With only cursors
	# (no selected text), a single quote is inserted at each cursor. Cursors
	# alongside selections are left alone: a column selection puts one at the
	# end of each line shorter than the box, and those lines shouldn't change.
	def run(self, edit):
		view = self.view
		original, edits = list(view.sel()), []
		options = read_options()
		only_cursors = all(region.empty() for region in original)

		for region in reversed(original):
			if region.empty():
				if only_cursors:
					view.insert(edit, region.begin(), "'")
					edits.append((region.begin(), 1))
				continue

			region = trim_end(view, region)

			for line in reversed(view.lines(region)):
				# Only the part of the first line from the selection onwards
				begin = max(line.begin(), region.begin())
				if begin == line.end() and begin > line.begin():
					# The selection starts at the end of this line, so nothing on
					# it is selected. (A line that's empty is still commented when
					# comment_empty_lines is on.)
					continue
				add_comment_to_region(view, edit, sublime.Region(begin, line.end()), edits, options)

		restore_selections(view, original, edits)
