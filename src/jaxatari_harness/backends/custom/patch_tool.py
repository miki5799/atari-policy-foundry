"""Codex 0.160's `apply_patch` tool definition (`core/src/tools/handlers/apply_patch_spec.rs`,
`core/assets/tools/apply_patch.lark`), as the model sees it.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness: the freeform tool definition
(`core/src/tools/handlers/apply_patch_spec.rs`) and its Lark grammar verbatim
(`core/assets/tools/apply_patch.lark`).
"""
NAME = 'apply_patch'
GRAMMAR = '''start: begin_patch hunk+ end_patch
begin_patch: "*** Begin Patch" LF
end_patch: "*** End Patch" LF?

hunk: add_hunk | delete_hunk | update_hunk
add_hunk: "*** Add File: " filename LF add_line+
delete_hunk: "*** Delete File: " filename LF
update_hunk: "*** Update File: " filename LF change_move? change?

filename: /(.+)/
add_line: "+" /(.*)/ LF -> line

change_move: "*** Move to: " filename LF
change: (change_context | change_line)+ eof_line?
change_context: ("@@" | "@@ " /(.+)/) LF
change_line: ("+" | "-" | " ") /(.*)/ LF
eof_line: "*** End of File" LF

%import common.LF
'''
# `create_apply_patch_freeform_tool(false)`; Responses Lite lists it in the `functions` namespace.
TOOL = {'type': 'custom', 'name': NAME,
        'description': 'The `apply_patch` tool can be used to edit files. This is a FREEFORM tool, '
                       'so do not wrap the patch in JSON.',
        'format': {'type': 'grammar', 'syntax': 'lark', 'definition': GRAMMAR}}
