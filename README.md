# ASPComment

ASPComment is a Sublime Text plugin for commenting and uncommenting lines with a single quote (`'`), the comment style used by Classic ASP, VBScript, and Visual Basic. It can add, remove, or toggle comments on every selected line.

It works with Sublime Text 2, 3, and 4.

## Background

ASPComment was written in 2012 for Sublime Text 2, which had no built-in way to comment VBScript with single quotes. In ASP files, its Toggle Comment only produced HTML comments (`<!-- -->`), which don't work inside `<% %>` blocks.

Since then, Sublime Text 3 and 4's built-in ASP syntax has learned VBScript's comment style. Inside a `<% %>` block, the built-in **Toggle Comment** (`Ctrl+/`, or `Cmd+/` on macOS) comments lines with `' `. In the HTML parts of the file it uses `<!-- -->` instead, which is usually what you want.

ASPComment is still useful if you want:

- **Comments in VBScript and Visual Basic files.** Sublime Text has no built-in syntax for `.vbs`, `.bas`, or `.cls` files, so its own Toggle Comment does nothing there. ASPComment works on the text itself, so it works in any file.
- **Separate add and remove commands.** Sublime's built-in command only toggles. With separate commands, you can comment out a block that already contains some commented lines, then later remove exactly one level of comments.
- **Control over placement.** The quote can go at the start of the line or after its indentation, and empty lines can be commented or skipped. See [Configuration](#configuration).

## Installation

- **Package Control (recommended):** install [Package Control](https://packagecontrol.io/installation), then run **Package Control: Install Package** from the Command Palette and choose **ASPComment**.
- **Manually:** clone or download this repository into a folder inside your Packages folder (**Preferences > Browse Packages...**). Any folder name works, for example `ASPComment` or `ASPComment-main` from GitHub's zip download. See the [Sublime Text packages documentation](https://www.sublimetext.com/docs/packages.html).

## Commands

All commands are available from the Command Palette (search for "ASPComment").

The add, remove, and toggle commands work on whole lines. Every line a selection touches is affected, even if only part of it is selected. With no selection, they act on the line the cursor is on. A selection that ends at the very start of a line (for example after `Shift+Down`) does not include that line. With multiple cursors or selections, each line is handled once.

### Add Comment

    asp_comment_add_comment

Adds a single quote to the start of each selected line. By default, lines that are already commented get another quote (see `allow_double_comments`), and empty lines are skipped (see `comment_empty_lines`).

### Remove Comment

    asp_comment_remove_comment

Removes one single quote from each selected line that starts with one, ignoring leading whitespace. Other lines are left unchanged.

### Toggle Comment

    asp_comment_toggle_comment

If any selected line is uncommented, comments all of them. If every selected line is already commented, removes one quote from each. Empty lines are skipped unless `comment_empty_lines` is on.

### Comment From Selection

    asp_comment_add_comment_at_selection

Adds a single quote at the start of the selection rather than the start of the line, so the rest of that line is commented out, along with any further lines the selection covers. With a column (box) selection, this comments out the end of each line at the same column, and lines shorter than the box are left unchanged. With no selected text, a quote is inserted at each cursor.

## Key Bindings

| Command | Windows | Linux | macOS |
| --- | --- | --- | --- |
| Toggle Comment | `Ctrl+'` | `Ctrl+'` | `Cmd+'` |
| Remove Comment | `Ctrl+Shift+'` | none | none |
| Add Comment | none | none | none |
| Comment From Selection | none | none | none |

Package Control [advises packages not to add default key bindings](https://docs.sublimetext.io/guide/package-control/submitting.html), because there aren't enough keys to go round. The bindings above have been the defaults since ASPComment's early releases, so they're kept for existing users. Everything else is left unbound, with commented-out suggestions in the default key bindings file. None of these keys currently clash with Sublime Text's own default key bindings.

To change them, use **Preferences > Package Settings > ASPComment > Key Bindings**, or **Preferences: ASPComment Key Bindings** in the Command Palette. This opens the defaults next to your own key bindings file; add your changes to your own file rather than editing the defaults. (On Sublime Text 2 and early Sublime Text 3 builds, before build 3124, the two files open as separate tabs instead.) For example:

```json
[
	{ "keys": ["ctrl+k", "ctrl+'"], "command": "asp_comment_add_comment_at_selection" }
]
```

## Configuration

To change a setting, open **Preferences > Package Settings > ASPComment > Settings** (or **Preferences: ASPComment Settings** in the Command Palette) and add it to your own settings file, which opens next to the defaults (or as a separate tab on Sublime Text 2 and early Sublime Text 3 builds). The defaults are:

```json
{
	"allow_double_comments": true,
	"comment_empty_lines": false,
	"comment_after_indent": false
}
```

- **`allow_double_comments`:** when true, Add Comment adds another quote to lines that are already commented. When false, it leaves them alone. With it off, Toggle Comment may remove comments you wrote yourself. Toggling a mix of commented and uncommented lines comments only the uncommented ones, so toggling again removes every line's quote, including the ones that were there before.
- **`comment_empty_lines`:** when true, Add Comment and Toggle Comment also comment empty lines.
- **`comment_after_indent`:** when true, the quote goes after the line's leading whitespace instead of at the very start of the line. This keeps the indentation intact, which helps Sublime features such as code folding.

## License

ASPComment is released under the [MIT License](LICENSE).
