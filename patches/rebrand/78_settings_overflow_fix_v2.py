#!/usr/bin/env python3
"""
78_settings_overflow_fix_v2.py — Fix BUG 2 (call order) + instrument BUG 1.

BUG 2 ROOT CAUSE: In setTextAndCheck (isNekoCell path), patch 77 called:
    textView.setMaxLines(2);        // ← sets 2-line cap
    textView.setSingleLine(false);  // ← internally calls setMaxLines(Integer.MAX_VALUE), UNDOES the cap!
    textView.setEllipsize(END);
The setSingleLine(false) call AFTER setMaxLines(2) resets maxLines to MAX_VALUE, so 3+ line
titles still overflow. Fix: reverse the order — setSingleLine(false) FIRST, THEN setMaxLines(2).

BUG 1 INSTRUMENTATION: Add a one-shot Log.d + Toast when the title contains "деликатный контент",
printing cell width, title measured/laid-out width, margins, and switch width. This gives us the
real numbers to fix the early-truncation in the next patch.

Usage: python3 78_settings_overflow_fix_v2.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # BUG 2 FIX: Replace the patch 77 block with the CORRECT call order.
    # setSingleLine(false) FIRST (resets maxLines to MAX_VALUE), THEN setMaxLines(2) (caps it).
    old_block = """        // Umbra STEP 77: cap subtitle-less title at 2 lines (fixes BUG 2: 3-line titles
        // overflow the cell). isNekoCell path only — stock stays at setMaxLines(0).
        if (isNekoCell) {
            textView.setMaxLines(2);
            textView.setSingleLine(false);
            textView.setEllipsize(android.text.TextUtils.TruncateAt.END);
        }"""

    new_block = """        // Umbra STEP 78: cap subtitle-less title at 2 lines. CORRECT ORDER:
        // setSingleLine(false) FIRST (it internally sets maxLines=MAX_VALUE), THEN setMaxLines(2)
        // to cap it. If setMaxLines runs first, setSingleLine(false) undoes it → 3+ line overflow.
        if (isNekoCell) {
            textView.setSingleLine(false);
            textView.setMaxLines(2);
            textView.setEllipsize(android.text.TextUtils.TruncateAt.END);
        }"""

    if old_block in s:
        s = s.replace(old_block, new_block, 1)
        changed += 1
        print("  setTextAndCheck: fixed call order (setSingleLine(false) BEFORE setMaxLines(2))")
    else:
        print("  WARNING: patch 77 block not found in setTextAndCheck")

    # BUG 1 INSTRUMENTATION: Add a one-shot Log.d + Toast in onLayout (after layout is complete)
    # when the title contains "деликатный контент". Print cell width, title width/margins, switch width.
    if "UMBRA_W" not in s:
        # Add the instrumentation in onMeasure (after super.onMeasure, before the method ends)
        # Actually better in onLayout — after layout the widths are final.
        # But there's no onLayout override (we removed it). Add one.
        onmeasure_end = """        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {"""

        instrumentation = """        }

        // Umbra STEP 78: BUG 1 instrumentation — one-shot log when title contains "деликатный контент"
        if (textView != null && !umbraInstrumented && textView.getText() != null
                && textView.getText().toString().contains("деликатный контент")) {
            umbraInstrumented = true;
            int cellW = getWidth();
            int titleMW = textView.getMeasuredWidth();
            int titleW = textView.getWidth();
            android.widget.FrameLayout.LayoutParams tlp = (android.widget.FrameLayout.LayoutParams) textView.getLayoutParams();
            int titleLM = tlp.leftMargin;
            int titleRM = tlp.rightMargin;
            int switchW = checkBox != null ? checkBox.getWidth() : (checkBoxSquare != null ? checkBoxSquare.getWidth() : -1);
            int switchLM = 0, switchRM = 0;
            if (checkBox != null) {
                android.widget.FrameLayout.LayoutParams clp = (android.widget.FrameLayout.LayoutParams) checkBox.getLayoutParams();
                switchLM = clp.leftMargin; switchRM = clp.rightMargin;
            } else if (checkBoxSquare != null) {
                android.widget.FrameLayout.LayoutParams clp = (android.widget.FrameLayout.LayoutParams) checkBoxSquare.getLayoutParams();
                switchLM = clp.leftMargin; switchRM = clp.rightMargin;
            }
            String msg = "UMBRA_W: cellW=" + cellW + " titleMW=" + titleMW + " titleW=" + titleW
                    + " titleLM=" + titleLM + " titleRM=" + titleRM
                    + " switchW=" + switchW + " switchLM=" + switchLM + " switchRM=" + switchRM
                    + " availableTitleW=" + (cellW - titleLM - titleRM);
            android.util.Log.d("UMBRA_W", msg);
            try {
                android.widget.Toast.makeText(getContext(), msg, android.widget.Toast.LENGTH_LONG).show();
            } catch (Throwable ignored) {}
        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {"""

        if onmeasure_end in s:
            s = s.replace(onmeasure_end, instrumentation, 1)
            changed += 1
            print("  Added BUG 1 instrumentation (UMBRA_W log + Toast for 'деликатный контент')")

            # Add the static guard field BEFORE the instrumentation uses it.
            # Must check for the FULL declaration (not just the token) because the instrumentation
            # block already contains the token name.
            if "private static boolean umbraInstrumented" not in s:
                s = s.replace(
                    "private boolean isMultiline;",
                    "private boolean isMultiline;\n    private static boolean umbraInstrumented = false; // Umbra STEP 78: one-shot BUG 1 instrumentation"
                )
        else:
            print("  WARNING: onMeasure end block not found for instrumentation")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n78_settings_overflow_fix_v2: {changed} changes")
print("  BUG 2: setSingleLine(false) BEFORE setMaxLines(2) (correct order — no self-cancel)")
print("  BUG 1: one-shot UMBRA_W instrumentation (cellW, titleMW, titleW, margins, switchW)")
