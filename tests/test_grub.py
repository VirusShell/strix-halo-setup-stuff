"""GRUB parser tests.

These tests are the one mandatory test surface for the tool. Corrupting
``/etc/default/grub`` can render the machine unbootable, so the pure-functional
parse and merge helpers must behave correctly on a variety of inputs.

Run: ``python3 -m unittest discover tests``
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "strix-halo-setup"
sys.path.insert(0, str(ROOT))

from lib.host import (  # noqa: E402
    TARGET_TTM_PAGES_LIMIT_MIN,
    audit_iommu_params,
    extract_cmdline_default,
    kernel_params_applied,
    merge_kernel_params,
    parse_cmdline_tokens,
    rewrite_grub_text,
)


# -- parse_cmdline_tokens -----------------------------------------------------


class ParseCmdlineTokensTests(unittest.TestCase):

    def test_empty(self):
        self.assertEqual(parse_cmdline_tokens(""), [])

    def test_whitespace_only(self):
        self.assertEqual(parse_cmdline_tokens("   "), [])

    def test_single(self):
        self.assertEqual(parse_cmdline_tokens("quiet"), ["quiet"])

    def test_multiple_spaces(self):
        self.assertEqual(
            parse_cmdline_tokens("quiet   splash   ttm.pages_limit=1024"),
            ["quiet", "splash", "ttm.pages_limit=1024"],
        )

    def test_preserves_order(self):
        tokens = parse_cmdline_tokens("a=1 b c=2 d")
        self.assertEqual(tokens, ["a=1", "b", "c=2", "d"])


# -- extract_cmdline_default --------------------------------------------------


class ExtractCmdlineDefaultTests(unittest.TestCase):

    def test_standard_double_quoted(self):
        text = 'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"\n'
        value, idx = extract_cmdline_default(text)
        self.assertEqual(value, "quiet splash")
        self.assertEqual(idx, 0)

    def test_standard_single_quoted(self):
        text = "GRUB_CMDLINE_LINUX_DEFAULT='quiet splash'\n"
        value, _ = extract_cmdline_default(text)
        self.assertEqual(value, "quiet splash")

    def test_unquoted(self):
        text = "GRUB_CMDLINE_LINUX_DEFAULT=quiet\n"
        value, _ = extract_cmdline_default(text)
        self.assertEqual(value, "quiet")

    def test_empty_value(self):
        text = 'GRUB_CMDLINE_LINUX_DEFAULT=""\n'
        value, _ = extract_cmdline_default(text)
        self.assertEqual(value, "")

    def test_absent(self):
        text = "GRUB_TIMEOUT=5\n"
        value, idx = extract_cmdline_default(text)
        self.assertEqual(value, "")
        self.assertIsNone(idx)

    def test_commented_out_line_ignored(self):
        text = (
            '# GRUB_CMDLINE_LINUX_DEFAULT="old"\n'
            'GRUB_CMDLINE_LINUX_DEFAULT="new"\n'
        )
        value, idx = extract_cmdline_default(text)
        self.assertEqual(value, "new")
        self.assertEqual(idx, 1)

    def test_last_assignment_wins(self):
        text = (
            'GRUB_CMDLINE_LINUX_DEFAULT="one"\n'
            'GRUB_CMDLINE_LINUX_DEFAULT="two"\n'
        )
        value, idx = extract_cmdline_default(text)
        self.assertEqual(value, "two")
        self.assertEqual(idx, 1)


# -- merge_kernel_params ------------------------------------------------------


class MergeKernelParamsTests(unittest.TestCase):

    # -- ttm.pages_limit rules -------------------------------------------

    def test_clean_file_adds_ttm_pages_limit_only(self):
        """Fresh cmdline gets ttm.pages_limit but NOT amd_iommu=off."""
        r = merge_kernel_params("quiet splash")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertIn("quiet", out)
        self.assertIn("splash", out)
        self.assertIn(f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}", out)
        self.assertNotIn("amd_iommu=off", out)
        self.assertEqual(r.added, [f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}"])

    def test_existing_ttm_pages_limit_above_min_kept(self):
        higher = TARGET_TTM_PAGES_LIMIT_MIN * 2
        r = merge_kernel_params(f"quiet ttm.pages_limit={higher}")
        self.assertIn(f"ttm.pages_limit={higher}", parse_cmdline_tokens(r.new_cmdline))
        self.assertEqual(r.replaced, [])

    def test_existing_ttm_pages_limit_below_min_raised(self):
        r = merge_kernel_params("ttm.pages_limit=1024")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertIn(f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}", out)
        self.assertNotIn("ttm.pages_limit=1024", out)

    # -- amd_iommu / iommu rules -----------------------------------------

    def test_amd_iommu_off_preserved_by_merge(self):
        """amd_iommu=off is preserved by merge — IOMMU audit handles it separately."""
        r = merge_kernel_params(f"quiet amd_iommu=off ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertIn("amd_iommu=off", out)
        self.assertNotIn("amd_iommu=off", r.removed)

    def test_iommu_off_preserved_by_merge(self):
        """iommu=off is preserved by merge — IOMMU audit handles it separately."""
        r = merge_kernel_params(f"quiet iommu=off ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertIn("iommu=off", out)
        self.assertNotIn("iommu=off", r.removed)

    def test_amd_iommu_on_preserved(self):
        """Explicit amd_iommu=on is a user choice that doesn't disable IOMMU."""
        r = merge_kernel_params(f"amd_iommu=on ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}")
        self.assertIn("amd_iommu=on", parse_cmdline_tokens(r.new_cmdline))
        self.assertNotIn("amd_iommu=on", r.removed)

    def test_iommu_pt_preserved(self):
        """iommu=pt keeps IOMMU on in passthrough mode — fine for NPU."""
        r = merge_kernel_params(f"quiet iommu=pt ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}")
        self.assertIn("iommu=pt", parse_cmdline_tokens(r.new_cmdline))
        self.assertNotIn("iommu=pt", r.removed)
        self.assertEqual(r.replaced, [])

    # -- deprecated key removal ------------------------------------------

    def test_legacy_amdgpu_gttsize_removed(self):
        r = merge_kernel_params("amdgpu.gttsize=131072")
        self.assertNotIn("amdgpu.gttsize=131072", parse_cmdline_tokens(r.new_cmdline))
        self.assertIn("amdgpu.gttsize=131072", r.removed)

    def test_legacy_ttm_page_pool_size_removed(self):
        r = merge_kernel_params("ttm.page_pool_size=131072")
        self.assertNotIn(
            "ttm.page_pool_size=131072", parse_cmdline_tokens(r.new_cmdline)
        )
        self.assertIn("ttm.page_pool_size=131072", r.removed)

    # -- no-op when already in target state ------------------------------

    def test_already_correct_is_unchanged(self):
        """Only ttm.pages_limit matters now; no amd_iommu=off in target."""
        cmd = f"quiet splash ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}"
        r = merge_kernel_params(cmd)
        self.assertEqual(
            set(parse_cmdline_tokens(r.new_cmdline)),
            set(parse_cmdline_tokens(cmd)),
        )
        self.assertFalse(r.changed)
        self.assertEqual(r.added, [])
        self.assertEqual(r.removed, [])
        self.assertEqual(r.replaced, [])

    # -- user-data preservation ------------------------------------------

    def test_unknown_user_params_preserved(self):
        r = merge_kernel_params(
            "quiet splash nvidia.modeset=0 mitigations=off custom_thing=yes"
        )
        out = parse_cmdline_tokens(r.new_cmdline)
        for tok in ("quiet", "splash", "nvidia.modeset=0",
                    "mitigations=off", "custom_thing=yes"):
            self.assertIn(tok, out)

    def test_empty_cmdline_only_adds_ttm(self):
        r = merge_kernel_params("")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertEqual(out, [f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}"])

    def test_multiple_spaces_collapsed(self):
        r = merge_kernel_params("quiet    splash")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertIn("quiet", out)
        self.assertIn("splash", out)
        self.assertTrue(all(tok for tok in out))

    def test_duplicate_user_tokens_preserved(self):
        """The parser doesn't dedupe unknown user params."""
        r = merge_kernel_params("debug debug")
        out = parse_cmdline_tokens(r.new_cmdline)
        self.assertEqual(out.count("debug"), 2)


# -- rewrite_grub_text --------------------------------------------------------


class RewriteGrubTextTests(unittest.TestCase):

    def test_replaces_existing_line(self):
        original = (
            "# Ubuntu default grub\n"
            "GRUB_TIMEOUT=5\n"
            'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"\n'
            "GRUB_DISABLE_OS_PROBER=false\n"
        )
        out = rewrite_grub_text(original, "quiet splash ttm.pages_limit=32505856")
        self.assertIn(
            'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash ttm.pages_limit=32505856"', out
        )
        self.assertIn("GRUB_TIMEOUT=5", out)
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", out)
        self.assertNotIn('GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"\n', out)

    def test_appends_when_absent(self):
        original = "GRUB_TIMEOUT=5\n"
        out = rewrite_grub_text(original, "ttm.pages_limit=32505856")
        self.assertIn('GRUB_CMDLINE_LINUX_DEFAULT="ttm.pages_limit=32505856"', out)

    def test_preserves_trailing_newline(self):
        original = 'GRUB_CMDLINE_LINUX_DEFAULT="old"\n'
        out = rewrite_grub_text(original, "new")
        self.assertTrue(out.endswith("\n"))

    def test_preserves_absence_of_trailing_newline(self):
        original = 'GRUB_CMDLINE_LINUX_DEFAULT="old"'
        out = rewrite_grub_text(original, "new")
        self.assertFalse(out.endswith("\n"))

    def test_escapes_embedded_double_quote(self):
        original = "GRUB_TIMEOUT=5\n"
        out = rewrite_grub_text(original, 'needs "quote"')
        self.assertIn(r'GRUB_CMDLINE_LINUX_DEFAULT="needs \"quote\""', out)

    def test_roundtrip_preserves_amd_iommu_off(self):
        """amd_iommu=off is preserved by merge — IOMMU audit is a separate step."""
        original = (
            "# /etc/default/grub\n"
            "GRUB_DEFAULT=0\n"
            "GRUB_TIMEOUT=5\n"
            'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash amd_iommu=off '
            f'ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}"\n'
            "GRUB_DISABLE_OS_PROBER=false\n"
        )
        value, _ = extract_cmdline_default(original)
        merged = merge_kernel_params(value)
        rewritten = rewrite_grub_text(original, merged.new_cmdline)
        new_value, _ = extract_cmdline_default(rewritten)
        out_tokens = parse_cmdline_tokens(new_value)
        self.assertIn("quiet", out_tokens)
        self.assertIn("splash", out_tokens)
        self.assertIn("amd_iommu=off", out_tokens)
        self.assertIn(f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}", out_tokens)

    def test_roundtrip_iommu_pt_user_preserved(self):
        """iommu=pt set for passthrough should survive merge + rewrite."""
        original = (
            'GRUB_CMDLINE_LINUX_DEFAULT="quiet iommu=pt amdgpu.gttsize=65536"\n'
        )
        value, _ = extract_cmdline_default(original)
        merged = merge_kernel_params(value)
        rewritten = rewrite_grub_text(original, merged.new_cmdline)
        new_value, _ = extract_cmdline_default(rewritten)
        out_tokens = parse_cmdline_tokens(new_value)
        self.assertIn("iommu=pt", out_tokens)
        self.assertNotIn("amdgpu.gttsize=65536", out_tokens)
        self.assertIn(f"ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}", out_tokens)


# -- audit_iommu_params -------------------------------------------------------


class IommuAuditTests(unittest.TestCase):

    def test_no_iommu_params(self):
        self.assertEqual(audit_iommu_params("quiet splash"), [])

    def test_amd_iommu_off_is_critical(self):
        findings = audit_iommu_params("quiet amd_iommu=off")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].token, "amd_iommu=off")
        self.assertEqual(findings[0].severity, "critical")

    def test_iommu_off_is_critical(self):
        findings = audit_iommu_params("quiet iommu=off")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].token, "iommu=off")
        self.assertEqual(findings[0].severity, "critical")

    def test_both_off_yields_two_findings(self):
        findings = audit_iommu_params("amd_iommu=off iommu=off")
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(f.severity == "critical" for f in findings))

    def test_iommu_pt_no_finding(self):
        """iommu=pt is a valid value and should not be flagged."""
        self.assertEqual(audit_iommu_params("iommu=pt"), [])

    def test_amd_iommu_force_isolation_no_finding(self):
        self.assertEqual(audit_iommu_params("amd_iommu=force_isolation"), [])

    def test_amd_iommu_invalid_value(self):
        findings = audit_iommu_params("amd_iommu=garbage")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "invalid")

    def test_iommu_invalid_value(self):
        findings = audit_iommu_params("iommu=garbage")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "invalid")

    def test_bare_iommu_without_value_ignored(self):
        """Bare 'iommu' with no =value is not audited (no-op in kernel)."""
        self.assertEqual(audit_iommu_params("iommu"), [])

    def test_mixed_valid_and_invalid(self):
        findings = audit_iommu_params("iommu=pt amd_iommu=off")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].token, "amd_iommu=off")
        self.assertEqual(findings[0].severity, "critical")


# -- kernel_params_applied ----------------------------------------------------


class KernelParamsAppliedTests(unittest.TestCase):

    def _with_cmdline(self, text: str) -> bool:
        """Run kernel_params_applied with a fake /proc/cmdline."""
        import lib.host as host_mod
        import tempfile, os
        fd, path = tempfile.mkstemp()
        try:
            os.write(fd, text.encode())
            os.close(fd)
            original = host_mod.PROC_CMDLINE
            host_mod.PROC_CMDLINE = Path(path)
            try:
                return kernel_params_applied()
            finally:
                host_mod.PROC_CMDLINE = original
        finally:
            os.unlink(path)

    def test_param_present_at_minimum(self):
        self.assertTrue(self._with_cmdline(
            f"BOOT_IMAGE=/vmlinuz quiet splash ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN}"
        ))

    def test_param_present_above_minimum(self):
        self.assertTrue(self._with_cmdline(
            f"quiet ttm.pages_limit={TARGET_TTM_PAGES_LIMIT_MIN * 2}"
        ))

    def test_param_below_minimum(self):
        self.assertFalse(self._with_cmdline("quiet ttm.pages_limit=1024"))

    def test_param_absent(self):
        self.assertFalse(self._with_cmdline("quiet splash"))

    def test_empty_cmdline(self):
        self.assertFalse(self._with_cmdline(""))

    def test_param_invalid_value(self):
        self.assertFalse(self._with_cmdline("ttm.pages_limit=notanumber"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
