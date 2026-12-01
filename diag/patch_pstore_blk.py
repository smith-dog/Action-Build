import sys

p = "kernel_platform/common/fs/pstore/blk.c"
s = open(p).read()

if "#include <linux/workqueue.h>" not in s:
    s = s.replace("#include <linux/mount.h>",
                  "#include <linux/mount.h>\n#include <linux/workqueue.h>", 1)

old_fn = "static int __init __best_effort_init(void)"
assert old_fn in s, "fn anchor missing"
s = s.replace(old_fn, "static int pstore_blk_register_once(void)", 1)

old_eb = "static __init const char *early_boot_devpath(const char *initial_devname)"
assert old_eb in s, "early_boot anchor missing"
s = s.replace(old_eb, "static const char *early_boot_devpath(const char *initial_devname)", 1)

anchor = "static int __init pstore_blk_init(void)"
assert anchor in s, "init anchor missing"
worker = """static void pstore_blk_retry_fn(struct work_struct *w);
static DECLARE_DELAYED_WORK(pstore_blk_retry_wq, pstore_blk_retry_fn);

static void pstore_blk_retry_fn(struct work_struct *w)
{
	static int tries;
	int ret;

	mutex_lock(&pstore_blk_lock);
	ret = pstore_blk_register_once();
	mutex_unlock(&pstore_blk_lock);
	if (!ret)
		return;
	if (tries++ < 1200)
		schedule_delayed_work(&pstore_blk_retry_wq,
				      msecs_to_jiffies(500));
}

"""
s = s.replace(anchor, worker + anchor, 1)

old_call = """	mutex_lock(&pstore_blk_lock);
	ret = __best_effort_init();
	mutex_unlock(&pstore_blk_lock);

	return ret;"""
new_call = """	mutex_lock(&pstore_blk_lock);
	ret = pstore_blk_register_once();
	mutex_unlock(&pstore_blk_lock);
	if (ret && best_effort)
		schedule_delayed_work(&pstore_blk_retry_wq, msecs_to_jiffies(2000));

	return ret;"""
assert old_call in s, "call anchor missing"
s = s.replace(old_call, new_call, 1)

open(p, "w").write(s)
print("pstore_blk async retry patch applied (v2)")