import sys

p = "kernel_platform/common/fs/pstore/blk.c"
s = open(p).read()

if "#include <linux/delay.h>" not in s:
    s = s.replace("#include <linux/mount.h>",
                  "#include <linux/mount.h>\n#include <linux/delay.h>", 1)

old = """	ret = __register_pstore_blk(best_effort_dev,
				    early_boot_devpath(blkdev));"""
new = """	{
		int __tries;
		for (__tries = 0; __tries < 300; __tries++) {
			ret = __register_pstore_blk(best_effort_dev,
						    early_boot_devpath(blkdev));
			if (!ret)
				break;
			msleep(100);
		}
	}"""

if old not in s:
    print("pattern not found; abort")
    sys.exit(1)

s = s.replace(old, new, 1)
open(p, "w").write(s)
print("pstore_blk retry patch applied")
