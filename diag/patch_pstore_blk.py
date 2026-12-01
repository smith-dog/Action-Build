import sys

p = "kernel_platform/common/fs/pstore/blk.c"
s = open(p).read()

# allow coexisting opens: drop O_EXCL
old_flags = "O_RDWR | O_DSYNC | O_NOATIME | O_EXCL"
if old_flags in s:
    s = s.replace(old_flags, "O_RDWR | O_DSYNC | O_NOATIME", 1)

if "#include <linux/workqueue.h>" not in s:
    s = s.replace("#include <linux/mount.h>",
                  "#include <linux/mount.h>\n#include <linux/workqueue.h>", 1)

old_fn = "static int __init __best_effort_init(void)"
assert old_fn in s, "fn anchor missing"
s = s.replace(old_fn, "static int pstore_blk_register_once(const char *devpath)", 1)

old_reg = """	ret = __register_pstore_blk(best_effort_dev,
				    early_boot_devpath(blkdev));"""
new_reg = """	ret = __register_pstore_blk(best_effort_dev, devpath);"""
assert old_reg in s, "register anchor missing"
s = s.replace(old_reg, new_reg, 1)

anchor = "static int __init pstore_blk_init(void)"
assert anchor in s, "init anchor missing"
block = """static char pstore_blk_cached_path[80];

static void pstore_blk_retry_fn(struct work_struct *w);
static DECLARE_DELAYED_WORK(pstore_blk_retry_wq, pstore_blk_retry_fn);

static void pstore_blk_retry_fn(struct work_struct *w)
{
	static int tries;
	int ret;

	mutex_lock(&pstore_blk_lock);
	ret = pstore_blk_register_once(pstore_blk_cached_path);
	mutex_unlock(&pstore_blk_lock);
	if (!ret)
		return;
	if (tries++ < 1200)
		schedule_delayed_work(&pstore_blk_retry_wq,
				      msecs_to_jiffies(500));
}

"""
s = s.replace(anchor, block + anchor, 1)

old_init = """	mutex_lock(&pstore_blk_lock);
	ret = __best_effort_init();
	mutex_unlock(&pstore_blk_lock);

	return ret;"""
new_init = """	strscpy(pstore_blk_cached_path, early_boot_devpath(blkdev),
		sizeof(pstore_blk_cached_path));
	mutex_lock(&pstore_blk_lock);
	ret = pstore_blk_register_once(pstore_blk_cached_path);
	mutex_unlock(&pstore_blk_lock);
	if (ret && best_effort)
		schedule_delayed_work(&pstore_blk_retry_wq, msecs_to_jiffies(2000));

	return ret;"""
assert old_init in s, "init body anchor missing"
s = s.replace(old_init, new_init, 1)

open(p, "w").write(s)
print("pstore_blk patch v4 applied (no O_EXCL, cached path)")