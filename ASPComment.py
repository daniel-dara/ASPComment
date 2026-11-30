import sublime, sublime_plugin

def settings():
	# Load lazily: in ST3+ settings aren't available at import time.
	return sublime.load_settings('ASPComment.sublime-settings')

def isLineUncommented(line):
	# A line is uncommented if it doesn't start with a single quote. Empty
	# lines only count when empty lines are commented.
	if checkFirstChar(line, "'"):
		return False

	return len(line.lstrip()) > 0 or bool(settings().get("comment_empty_lines"))

def checkFirstChar(line, char):
	# Whether the first non-whitespace character of line is char
	return line.lstrip().startswith(char)

def indentLength(line):
	return len(line) - len(line.lstrip())

def canAddComment(line):
	# IF the first character isn't a single quote OR double quotes are allowed
	# AND the line is not empty or empty lines are allowed
	# THEN the line can be commented.
	return ((not checkFirstChar(line, "'") or settings().get("allow_double_comments")) and
		(len(line.lstrip()) > 0 or settings().get("comment_empty_lines")))

def addCommentToRegion(view, edit, region):
	# Comment out the text in region (a line or the end of one) by inserting a
	# single quote, rather than replacing the text, so cursors and selections
	# stay where they were.
	text = view.substr(region)

	if canAddComment(text):
		if settings().get("comment_after_indent"):
			# preserve indentation by adding quote between leading whitespace
			# and rest of line
			point = region.begin() + indentLength(text)
		else:
			point = region.begin()

		view.insert(edit, point, "'")

def removeCommentFromRegion(view, edit, region):
	# IF the first non-whitespace character is a single quote
	# THEN remove it
	text = view.substr(region)

	if checkFirstChar(text, "'"):
		point = region.begin() + indentLength(text)
		view.erase(edit, sublime.Region(point, point + 1))

def trimEnd(view, region):
	# A multi-line selection that ends at column 0 (e.g. after Shift+Down)
	# doesn't include the line it ends on.
	begin, end = region.begin(), region.end()
	row, col = view.rowcol(end)

	if col == 0 and row > view.rowcol(begin)[0]:
		end -= 1

	return sublime.Region(begin, end)

def selectedBlocks(view):
	# Expand each selection to the whole lines it touches (an empty selection
	# is the cursor's line) and merge blocks that overlap, so a line touched
	# by several selections is only handled once.
	blocks = []

	for region in view.sel():
		region = trimEnd(view, region)
		block = sublime.Region(view.line(region.begin()).begin(), view.line(region.end()).end())

		if blocks and block.begin() <= blocks[-1].end():
			blocks[-1] = blocks[-1].cover(block)
		else:
			blocks.append(block)

	return blocks

def selectedLines(view):
	# Every line touched by the selections, last first. Editing from the end of
	# the file backwards keeps the positions of earlier lines valid.
	lines = []

	for block in selectedBlocks(view):
		lines.extend(view.lines(block))

	return reversed(lines)

class AspCommentAddCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		# Add a single quote in front of each selected line
		for line in selectedLines(self.view):
			addCommentToRegion(self.view, edit, line)



class AspCommentRemoveCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		# Remove the single quote in front of each selected line, if it has one
		for line in selectedLines(self.view):
			removeCommentFromRegion(self.view, edit, line)



class AspCommentToggleCommentCommand(sublime_plugin.TextCommand):
	def run(self, edit):
		view = self.view

		for block in reversed(selectedBlocks(view)):
			lines = view.lines(block)

			# If any line is uncommented, comment the whole block; otherwise
			# remove the comments.
			if any(isLineUncommented(view.substr(line)) for line in lines):
				toggle = addCommentToRegion
			else:
				toggle = removeCommentFromRegion

			for line in reversed(lines):
				toggle(view, edit, line)



class AspCommentAddCommentAtSelectionCommand(sublime_plugin.TextCommand):
	# Comment out from the start of each selection to the end of its line, and
	# any further lines the selection covers. With a column (box) selection this
	# comments out the end of each line at the same column. With no selection,
	# a single quote is inserted at the cursor.
	def run(self, edit):
		view = self.view

		for region in reversed(list(view.sel())):
			if region.empty():
				view.insert(edit, region.begin(), "'")
				continue

			region = trimEnd(view, region)

			for line in reversed(view.lines(region)):
				# Only the part of the first line from the selection onwards
				begin = max(line.begin(), region.begin())
				addCommentToRegion(view, edit, sublime.Region(begin, line.end()))
