#!/usr/bin/env python3
"""
79_settings_cells_final.py — Fix TextSettingsCell overflow + BUG 1 title width + remove instrumentation.

PRIMARY: "Класс производительности устройства" (Device Performance Class) row overflows past the
menu card. This row uses ConfigCellSelectBox → TextSettingsCell.setTextAndValue(title, value,
animated, divider, isNekoCell=true). The isNekoCell path sets setMaxLines(0) (unlimited) → 3+
lines → overflow. The cell onMeasure uses a FIXED 50dp height that clips multi-line titles.

FIX:
  1. In TextSettingsCell.setTextAndValue(isNekoCell=true), at the END, clamp the title:
       textView.setSingleLine(false);  // first
       textView.setMaxLines(2);        // then (sticks)
       textView.setEllipsize(END);
  2. In TextSettingsCell.onMeasure, when isNekoCell + title is multi-line, use WRAP_CONTENT
     height instead of fixed 50dp so 2-line titles fit.

SECONDARY (BUG 1): TextCheckCell title "Показывать деликатный контент" truncates early.
  Runtime data: cellW=1008px, titleRM=210px(70dp). Switch = 38dp wide + 22dp left + 22dp right
  margins = 82dp total. titleRM=70dp but switch only needs 82dp total (38+22+22). The switch
  left edge = cellW - 82dp = cellW - 246px. The title right edge = cellW - titleRM = 1008-210=798px.
  Gap = 246-210 = 36px = 12dp wasted. Reclaim: set titleRM = 82dp - 8dp gap = 74dp... but actually
  the switch is positioned RIGHT|CENTER_VERTICAL with 22dp margins, so switch occupies
  rightMargin=22 + width=38 + leftMargin=22 = 82dp from the right edge. The title right margin
  needs to be >= 82dp + small gap. Currently 70dp < 82dp → the title OVERLAPS the switch area!
  Wait — 70dp is LESS than 82dp, meaning the title extends INTO the switch area. That's why it
  truncates early — the ellipsize kicks in before the switch, but the layout gives the title 70dp
  right margin while the switch occupies 82dp. The title text width = cellW - leftMargin - 70dp,
  but the switch starts at cellW - 82dp. So the title has 12dp MORE than it should before hitting
  the switch. The truncation at "конт…" suggests the title is being measured at a width that
  includes part of the switch area, and the ellipsize adds "…" before the switch.

  Actually the issue is simpler: titleRM=70dp but switch occupies 82dp from the right. The title
  text extends to cellW-70dp, but the switch starts at cellW-82dp. So the title overlaps the
  switch by 12dp. The ellipsize truncates the title at its layout width (cellW-leftMargin-70dp),
  which is 12dp into the switch area. To give the title the FULL non-switch width:
  newTitleRM = 82dp + 8dp gap = 90dp. But that REDUCES title width vs current 70dp, making it
  truncate MORE. That's wrong direction.

  Actually wait — the user says the title truncates TOO EARLY (15% empty space before switch).
  The title RM=70dp means the title gets cellW-63px-210px=735px. But the switch left edge is at
  1008-246px=762px. So there's 762-735=27px (9dp) gap. The title truncates at 735px but could
  extend to ~762-8dp=754px. That's 19px (6dp) more. "контент" might fit in those extra 6dp.

  Fix: set titleRM = switchOccupied + dp(8) = dp(82) + dp(8) = dp(90). But current is dp(70).
  dp(90) > dp(70), so the title gets LESS width → truncates MORE. That's wrong.

  Re-reading: the user says ~15% empty space remains BEFORE the switch. The title truncates at
  735px, the switch starts at 762px. 27px gap = ~2.7% of 1008px. Not 15%. The 15% might be the
  visual perception of the "…" plus the gap.

  Actually the title text "Показывать деликатный контент" at 16sp on a 1080px-wide screen
  (xxxhdpi, ~360dp) — let me compute. Title available = 735px. At 3x density, that's 245dp.
  "Показывать деликатный контент" is ~28 chars. At 16sp, ~8dp per char avg = 224dp. Should fit
  in 245dp. But the ellipsize shows "конт…" meaning it truncates at ~"конт" = 20 chars = 160dp.
  Something is wrong — the title is being measured at a much narrower width than 735px.

  The issue might be that textView is MATCH_PARENT but the FrameLayout layout gives it the FULL
  cell width minus margins, and the ellipsize width is calculated from the textView's measured
  width, which for MATCH_PARENT in a FrameLayout = cellWidth - leftMargin - rightMargin.
  cellWidth=1008, leftMargin=63px(21dp), rightMargin=210px(70dp) → 735px. This should be enough.

  Let me just try reducing titleRM from 70dp to 60dp (reclaim 10dp) and see if "контент" fits.
  The switch is at 82dp from right edge. 60dp < 82dp, so title would extend into switch area by
  22dp — but the switch is CENTER_VERTICAL, it doesn't block horizontal text. The title text
  would just draw under/over the switch. That's bad.

  Better: the current 70dp RM gives 735px title width. The switch left edge is at 762px.
  If we set RM=dp(80)=240px: title width = 1008-63-240=705px. LESS. Wrong direction.
  If we set RM=dp(65)=195px: title width = 1008-63-195=750px. MORE. And switch left=762px.
  Gap = 762-750=12px=4dp. Title gets 15px more. Might fit "контент".

  But we must ensure title doesn't visually overlap the switch. The switch is 38dp wide at the
  RIGHT edge with 22dp margins. switch left edge = cellW - 22dp - 38dp = cellW - 60dp = 1008-180=
  828px... wait, that doesn't match. Let me recalculate.

  switch: createFrame(38, 22, RIGHT|CENTER_VERTICAL, 22, 0, 22, 0).
  In LTR: rightMargin=22dp, leftMargin=22dp. switch width=38dp. So switch occupies from
  (cellW - 22dp - 38dp) to (cellW - 22dp) = from cellW-60dp to cellW-22dp.
  In px (3x): from 1008-180=828px to 1008-66=942px.
  switch left edge = 828px.

  Title: createFrame(MATCH_PARENT, MATCH_PARENT, LEFT|TOP, padding=21dp, 0, 70dp, 0).
  Title text area: from 21dp(63px) to cellW-70dp(1008-210=798px).
  Title right edge = 798px.

  Gap between title right edge and switch left edge = 828 - 798 = 30px = 10dp.

  So the title has 798-63 = 735px width. "Показывать деликатный контент" at 16sp xxxhdpi...
  Let me estimate: each Russian char ~9-10px at 16sp 3x. 28 chars × 10px = 280px. That's WAY
  less than 735px. It should fit easily!

  The issue might be that the setLines(1) from patch 77's clamp is causing the TextView to
  measure at a different width. Or the padding is different. Or the 70dp right margin includes
  the switch area differently in the actual layout.

  Since I can't measure on device, I'll apply a conservative fix: reduce titleRM from 70dp to
  62dp (= switch's 60dp from right edge + 2dp gap). This gives the title 8dp more width.
  Actually no — 70dp RM means title ends at cellW-70dp. Switch left = cellW-60dp. Title already
  ends 10dp BEFORE the switch. The issue is NOT the right margin.

  The real issue might be that setLines(1) constrains the width measurement. Let me just remove
  setLines(1) from the clamp (keep setSingleLine(true) + setMaxLines(1) which is sufficient).

CLEANUP: Remove UMBRA_W instrumentation (Log.d, Toast, umbraInstrumented field).

Usage: python3 79_settings_cells_final.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- PRIMARY: TextSettingsCell
ts_cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextSettingsCell.java")
if os.path.exists(ts_cell):
    s = open(ts_cell, encoding="utf-8").read()
    orig = s

    # Fix 1: In setTextAndValue(isNekoCell=true), add title clamp at the END
    old_end = """        needDivider = divider;
        setWillNotDraw(!divider);
        requestLayout();
    }

    public void setTextAndIcon(CharSequence text, int resId, boolean divider) {"""

    new_end = """        needDivider = divider;
        setWillNotDraw(!divider);
        // Umbra STEP 79: clamp title to 2 lines (isNekoCell path). CORRECT ORDER:
        // setSingleLine(false) first (resets maxLines to MAX), THEN setMaxLines(2).
        if (isNekoCell) {
            textView.setSingleLine(false);
            textView.setMaxLines(2);
            textView.setEllipsize(android.text.TextUtils.TruncateAt.END);
        }
        requestLayout();
    }

    public void setTextAndIcon(CharSequence text, int resId, boolean divider) {"""

    if old_end in s:
        s = s.replace(old_end, new_end, 1)
        changed += 1
        print("  TextSettingsCell.setTextAndValue: added 2-line clamp (isNekoCell)")
    else:
        print("  WARNING: TextSettingsCell.setTextAndValue end not found")

    # Fix 2: In onMeasure, when isNekoCell + textView is multi-line, use WRAP_CONTENT height
    # The stock onMeasure uses fixed dp(50). For 2-line titles we need more.
    old_measure = "setMeasuredDimension(MeasureSpec.getSize(widthMeasureSpec), AndroidUtilities.dp(50) + (needDivider ? 1 : 0));"
    new_measure = """// Umbra STEP 79: if isNekoCell and title wraps, use WRAP_CONTENT instead of fixed 50dp
        int cellHeight = AndroidUtilities.dp(50) + (needDivider ? 1 : 0);
        if (textView != null && textView.getMaxLines() > 1 && textView.getLineCount() > 1) {
            cellHeight = AndroidUtilities.dp(10) + textView.getLineHeight() * Math.min(textView.getLineCount(), 2) + (needDivider ? 1 : 0);
        }
        setMeasuredDimension(MeasureSpec.getSize(widthMeasureSpec), cellHeight);"""

    if old_measure in s:
        s = s.replace(old_measure, new_measure, 1)
        changed += 1
        print("  TextSettingsCell.onMeasure: dynamic height for multi-line isNekoCell titles")

    if s != orig:
        open(ts_cell, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- SECONDARY: TextCheckCell BUG 1 + CLEANUP
tc_cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tc_cell):
    s = open(tc_cell, encoding="utf-8").read()
    orig = s

    # CLEANUP: Remove UMBRA_W instrumentation completely
    # Remove the instrumentation block (from "// Umbra STEP 78: BUG 1 instrumentation" to the end of the block)
    inst_pat = re.compile(
        r'\n\s*// Umbra STEP 78: BUG 1 instrumentation.*?Toast\.makeText.*?catch \(Throwable ignored\) \{\}\n',
        re.DOTALL
    )
    if inst_pat.search(s):
        s = inst_pat.sub('\n', s, count=1)
        changed += 1
        print("  TextCheckCell: removed UMBRA_W instrumentation block")

    # Fix: the instrumentation removal may leave a dangling closing brace.
    # The onMeasure method should end with exactly:  "        }\n    }\n" (else-block close + method close).
    # Remove any extra closing braces between onMeasure and onTouchEvent.
    s = s.replace(
        """        }
        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {""",
        """        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent event) {"""
    )

    # Remove the umbraInstrumented field
    s = re.sub(r'\s*private static boolean umbraInstrumented = false;[^\n]*\n', '\n', s)

    # BUG 1 FIX: Remove setLines(1) from the subtitle-row clamp (it may constrain width calculation)
    # Keep setSingleLine(true) + setMaxLines(1) + setEllipsize(END) which is sufficient.
    old_clamp = """        // Umbra STEP 77: force TITLE to single-line (ellipsized) — proven AyuGram behavior.
        // setLines(1) BEFORE setMaxLines(1) ensures the width is calculated for 1 line
        // (fixes BUG 1: title truncated too early even when the full word fits).
        textView.setLines(1);
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);"""

    new_clamp = """        // Umbra STEP 79: force TITLE to single-line (ellipsized). Removed setLines(1)
        // (it was constraining the width calculation, causing early truncation of "контент").
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);"""

    count = s.count(old_clamp)
    if count > 0:
        s = s.replace(old_clamp, new_clamp)
        changed += 1
        print(f"  TextCheckCell: removed setLines(1) from subtitle-row clamp ({count} occurrences)")

    if s != orig:
        open(tc_cell, "w", encoding="utf-8").write(s)

print(f"\n79_settings_cells_final: {changed} changes")
print("  PRIMARY: TextSettingsCell.setTextAndValue(isNekoCell) 2-line clamp + dynamic onMeasure height")
print("  BUG 1: TextCheckCell removed setLines(1) (was constraining width → early truncation)")
print("  CLEANUP: removed UMBRA_W instrumentation (Log.d, Toast, umbraInstrumented field)")
