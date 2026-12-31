#!/usr/bin/env python3
"""Exercise actual Settings source methods with an isolated libgtop/DMI fixture.
No calls into the host's CPU, memory, disk or hostname services.
"""
import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def fn(text, name):
    m = re.search(r'(?m)^' + re.escape(name) + r' \([^\n]*\)\n\{', text)
    if not m:
        raise ValueError(f"upstream method missing: {name}")
    return text[m.start():text.index('\n}', m.end()) + 2]


ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('source', type=Path, help='51.2.1 release, already patched')
args = ap.parse_args()
folder = args.source.resolve() / 'panels/system/about'
code = (folder / 'cc-about-page.c').read_text()
for method in ('on_copy_row_activated_cb', 'cc_about_page_setup_overview'):
    body = fn(code, method)
    assert 'memory_text = format_memory_details ();' in body
    assert 'cpu_text = get_cpu_info ();' in body
assert 'adw_action_row_set_subtitle (self->memory_row, memory_text)' in code
assert 'adw_action_row_set_subtitle (self->processor_row, cpu_text)' in code
header = """
#include <glib.h>
#include <glib/gi18n.h>
#include <glibtop/sysinfo.h>
#include "info-cleanup.h"
#include <locale.h>
static glibtop_sysinfo fixture;
static gboolean present = TRUE;
static guint64 firmware, kernel;
static guint n_kernel_calls;
const glibtop_sysinfo *glibtop_get_sysinfo(void) { return present ? &fixture : NULL; }
static guint64 get_ram_size_dmi(void) { return firmware; }
static guint64 get_ram_size_libgtop(void) { ++n_kernel_calls; return kernel; }
"""
main = r"""
static void expect_owned(char *actual, const char *expect) {
  g_assert_cmpstr(actual, ==, expect); g_free(actual);
}
int main(void) {
  setlocale(LC_ALL, "C");
  present = FALSE;
  expect_owned(get_cpu_info(), "Not reported");
  present = TRUE;
  expect_owned(get_cpu_info(), "Not reported");
  fixture.ncpu = G_N_ELEMENTS(fixture.cpuinfo) + 1;
  expect_owned(get_cpu_info(), "Not reported");
  fixture.ncpu = 1;
  expect_owned(get_cpu_info(), "1 logical processor (model not reported)");
  fixture.ncpu = 8;
  fixture.cpuinfo[0].values = g_hash_table_new(g_str_hash, g_str_equal);
  GHashTable *values = fixture.cpuinfo[0].values;
  g_hash_table_insert(values, "CPU implementer", "0x41");
  g_hash_table_insert(values, "processor", "0");
  expect_owned(get_cpu_info(), "8 logical processors (model not reported)");
  fixture.ncpu = 2;
  fixture.cpuinfo[1].values = values;
  g_hash_table_insert(values, "model name", "  ");
  g_hash_table_insert(values, "Model Name", "Known model");
  expect_owned(get_cpu_info(), "Known model × 2");
  g_hash_table_unref(values);

  /* Firmware and kernel accounts are distinct; prefer firmware and never
     read the kernel fallback in that branch. 0 is not 0 bytes of RAM. */
  expect_owned(format_memory_details(), "Not reported");
  kernel = (guint64) 4 << 30;
  g_autofree char *ksize = g_format_size_full(kernel, G_FORMAT_SIZE_IEC_UNITS);
  g_autofree char *kexpected = g_strdup_printf("%s (total reported by the kernel)", ksize);
  expect_owned(format_memory_details(), kexpected);
  firmware = (guint64) 8 << 30;
  guint prev = n_kernel_calls;
  g_autofree char *fsize = g_format_size_full(firmware, G_FORMAT_SIZE_IEC_UNITS);
  g_autofree char *fexpected = g_strdup_printf("%s (installed memory reported by firmware)", fsize);
  expect_owned(format_memory_details(), fexpected);
  g_assert_cmpuint(n_kernel_calls, ==, prev);
  return 0;
}
"""


def flags(env, option):
    if env in os.environ:
        return shlex.split(os.environ[env])
    return shlex.split(subprocess.check_output(
        ['pkg-config', option, 'glib-2.0', 'libgtop-2.0'], text=True))


with tempfile.TemporaryDirectory() as ts:
    t = Path(ts)
    (t/'config.h').touch()
    src = t/'test.c'
    src.write_text(header + '\nchar *\n' + fn(code, 'get_cpu_info') +
                   '\nstatic char *\n' + fn(code, 'format_memory_details') + '\n' + main)
    exe = t/'about'
    subprocess.run([os.environ.get('CC', 'cc'), '-std=gnu11', '-Werror=implicit-function-declaration',
                    '-Werror=return-type', '-I'+str(t), '-I'+str(folder),
                    *flags('ABOUT_CFLAGS', '--cflags'), str(src), str(folder/'info-cleanup.c'),
                    *flags('ABOUT_LIBS', '--libs'), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print('PASS: compiled actual About methods and model cleanup; 6 CPU, 3 memory cases, both UI/report call sites.')
