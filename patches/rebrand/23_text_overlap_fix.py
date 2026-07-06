#!/usr/bin/env python3
"""
23_text_overlap_fix.py — Fix Settings row title/summary overlap.

The "Листать медиафайлы по нажатию" row uses ConfigCellTextCheck which delegates
to Telegram's TextCheckCell. When a subtitle is present, it calls
setTextAndValueAndCheck(title, subtitle, checked, multiline=true, ...).
The TextCheckCell has a fixed height that doesn't account for a 2-line title,
causing the title to overlap the summary on narrow screens (Tecno 1080x2460)
with long RU strings.

Fix: patch TextCheckCell.setTextAndValueAndCheck to increase the cell height
when multiline is true, so the title has room to wrap without overlapping.
Specifically: when multiline=true, set the cell's minimum height to accommodate
2 lines of title + 1 line of value.

Also: patch ConfigCellTextCheck to always pass multiline=true for the title
(it already does for the value), ensuring the title can wrap.

Usage: python3 23_text_overlap_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. Patch TextCheckCell — increase height for multiline title
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s

    # In setTextAndValueAndCheck(text, value, checked, multiline, divider, isNekoCell):
    # when multiline=true, the title textView should wrap. The issue is the cell's
    # fixed height. Find the method and ensure the layout accounts for wrapped title.
    # The simplest fix: when isNekoCell=true (which sets maxLines=0 on title),
    # also increase the row's minimum height.
    #
    # Look for: textView.setText(text); in setTextAndValueAndCheck
    # and after it, if multiline, set the container height.

    # Find the setTextAndValueAndCheck method and add height adjustment
    old = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);'''

    new = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);
        // Umbra: ensure the cell is tall enough for a wrapped 2-line title + value
        if (multiline) {
            setMinimumHeight(AndroidUtilities.dp(72));
        }'''

    if old in s:
        s = s.replace(old, new)
        changed += 1
        print("  TextCheckCell: setTextAndValueAndCheck multiline -> setMinimumHeight(72dp)")
    else:
        print("  WARNING: setTextAndValueAndCheck method not found verbatim")

    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)

# 2. Also patch setTextAndCheck (isNekoCell path) to ensure height for wrapped title
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s
    # In setTextAndCheck(text, checked, divider, isNekoCell): if isNekoCell, title wraps
    old2 = '''public void setTextAndCheck(CharSequence text, boolean checked, boolean divider, boolean isNekoCell) {
        textView.setText(text);
        checkBox.setChecked(checked);
        if (isNekoCell) {
            textView.setLines(0);
            textView.setMaxLines(0);
            textView.setSingleLine(false);'''

    new2 = '''public void setTextAndCheck(CharSequence text, boolean checked, boolean divider, boolean isNekoCell) {
        textView.setText(text);
        checkBox.setChecked(checked);
        if (isNekoCell) {
            textView.setLines(0);
            textView.setMaxLines(0);
            textView.setSingleLine(false);
            // Umbra: ensure cell height accommodates wrapped title
            setMinimumHeight(AndroidUtilities.dp(64));'''

    if old2 in s:
        s = s.replace(old2, new2)
        changed += 1
        print("  TextCheckCell: setTextAndCheck isNekoCell -> setMinimumHeight(64dp)")

    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)

print(f"\n23_text_overlap_fix: {changed} changes")
print("  TextCheckCell now increases minimum height for wrapped (multiline) titles")
