#!/usr/bin/env bash
set -euo pipefail
SRC="${1:?usage: apply_all.sh <nagramx-src-root>}"
PATCH_DIR="$(cd "$(dirname "$0")" && pwd)"
ICONS="$PATCH_DIR/icons"
BUILDKIT="$(cd "$PATCH_DIR/../.." && pwd)"

echo "============================================"
echo "  Applying Umbra rebrand patches to: $SRC"
echo "  ICONS=$ICONS"
echo "  BUILDKIT=$BUILDKIT"
echo "============================================"

# Scripts that take only SRC (1 arg)
for step in \
  01_app_name 02_package_id 04_manifest 05_notification_icon 06_about \
  07_default_theme 08_icon_switcher 09_app_name_fix 10_download_path \
  11_login_logo 13_global_accent 14_intro 15_icon_switcher \
  16_manifest_icons 17_global_accent_fix 18_intro_fix 19_base_theme_keys \
  20_intro_logo_fix 22_icon_previews_fix 24_accent_safety_net \
  25_intro_imagespan_fix 26_icon_preview_real 27_text_overlap_fix2 \
  28_intro_npe_fix 29_accent_currentcolors 30_icon_selector_real \
  31_text_overlap_fix3 33_intro_title 34_accent_hue_remap \
  35_icon_selector_flat 37_intro_title_code 39_photoviewer_menu \
  40_notification_icon 41_remove_legacy_icons 42_text_overlap_final \
  43_remove_keep_data 44_photoviewer_menu_fix 45_notification_icon_fix \
  47_text_overlap_real_fix 49_text_overlap_title_fix 51_text_overlap_final \
  53_icon_selector_uniform 55_icon_selector_foreground 57_settings_icon_real \
  58_cleanup 59_icon_selector_fg_uniform 60_cleanup_final 62_lottie 63_lottie_clean \
  64_loading_anim_clean 65_single_animated_logo 66_intro_play_once_and_deblack \
  67_clean_alpha_edge 68_true_dematte 69_background_operation \
  70_settings_l10n_cleanup 71_l10n_fix_v2 72_settings_title_multiline \
  73_settings_title_multiline_fix 76_settings_title_singleline_restore \
  77_settings_title_overflow_fix 78_settings_overflow_fix_v2 \
  79_settings_cells_final 80_background_row_wire \
  81_bg_row_diagnostic 82_background_screen_l10n \
  83_background_hardening 84_background_hardening_v2 \
  85_background_ontimeout_android14 \
  86_background_keepalive_connection \
  87_lockscreen_call_fullscreen_intent \
  88_lockscreen_call_oem_perm \
  89_build_row_umbra_stamp \
  90_lockscreen_call_deeplink_polish \
  91_lockscreen_call_guide_honest \
  92_umbra_app_lock \
  93_remove_app_lock_rows \
  94_passcode_toggle_rebrand \
  96_peer_view_history \
  97_umbra_view_history_lock \
  98_umbra_view_history_lock_fix \
  99_umbra_view_history_gate_fragment \
  100_umbra_gate_biometric_fullscreen \
  101_umbra_gate_single_fingerprint \
  102_umbra_gate_fix_fingerprint_button \
  103_umbra_gate_remove_checkmark \
  106_verCode_1264 \
  107_pack_report_extract \
  108_bundle_evidence_fresh_memo \
  109_awg_engine_bundle \
  110_warp_config_scaffold \
  111_awg_config_parse_test \
  112_warp_keygen \
  113_warp_key_repository \
  114_warp_registration_client \
  115_warp_register \
  116_warp_config_builder \
  117_warp_fallback \
  118_warp_provisioner \
  119_warp_split_tunnel \
  120_warp_dns_bootstrap \
  121_warp_protect_contract \
  122_warp_tunnel \
  123_warp_engagement_policy \
  124_warp_engine \
  125_warp_settings_toggle \
  126_warp_device_backend \
  127_warp_consent_result_gated \
  128_warp_register_diagnostics \
  129_warp_bootstrap_cold_start \
  130_masque_vpnservice \
  131_masque_aar_bundle \
  132_masque_backend \
  133_warp_engine_seam \
  134_masque_wire_controller \
  135_masque_fgs \
; do
  script="$PATCH_DIR/${step}.py"
  if [ -f "$script" ]; then
    echo
    echo ">>> $step"
    python3 "$script" "$SRC"
  fi
done

# Scripts that take SRC + extra arg (2 args)
for pair in \
  "03_install_icons $ICONS" \
  "12_fcm $BUILDKIT" \
  "21_adaptive_icon_bg $BUILDKIT" \
  "38_intro_logo_feathered $BUILDKIT" \
; do
  step=$(echo "$pair" | cut -d' ' -f1)
  arg2=$(echo "$pair" | cut -d' ' -f2)
  script="$PATCH_DIR/${step}.py"
  if [ -f "$script" ]; then
    echo
    echo ">>> $step"
    python3 "$script" "$SRC" "$arg2"
  fi
done

echo
echo "============================================"
echo "  STEP 0.8.1-fix19 rebrand applied."
echo "============================================"
