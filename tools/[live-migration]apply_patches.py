# Copyright (c) Huawei Technologies Co., Ltd. 2023-2026. All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import os
import subprocess
import sys
import logging


logging.basicConfig(level=logging.INFO)
PATCH_PREFIX = '[live-migration]'

def apply_patches(patch_dir):
    if not os.path.isdir(patch_dir):
        logging.error(f"错误：指定的路径 '{patch_dir}' 不是一个有效的文件夹。")
        return

    # 只取一次目录快照，patches / ignored 均基于同一份文件列表计算
    files = os.listdir(patch_dir)

    # 只处理以 [live-migration] 开头、以 .patch 结尾的补丁，并按文件名排序
    patches = sorted(
        f for f in files
        if f.startswith(PATCH_PREFIX) and f.endswith('.patch')
    )

    ignored = [
        f for f in files
        if f.endswith('.patch') and not f.startswith(PATCH_PREFIX)
    ]
    if ignored:
        logging.info(f"已忽略 {len(ignored)} 个非 {PATCH_PREFIX} 系列补丁。")

    if not patches:
        logging.error(f"未找到任何 {PATCH_PREFIX}*.patch 文件。")
        sys.exit(1)

    logging.info(f"发现 {len(patches)} 个补丁，开始依次应用...")

    for index, patch in enumerate(patches, 1):
        patch_path = os.path.abspath(os.path.join(patch_dir, patch))
        logging.info(f"正在应用补丁 [{index}/{len(patches)}]：{patch}")
        try:
            subprocess.run(['git', 'apply', patch_path], check=True)
        except subprocess.CalledProcessError:
            logging.error(f"应用补丁 {patch} 失败。请手动处理冲突。")
            break

if __name__ == "__main__":
    if len(sys.argv) != 2:
        logging.error("用法：python [live-migration]apply_patches.py <patch目录路径>")
    else:
        patch_directory = sys.argv[1]
        apply_patches(patch_directory)

