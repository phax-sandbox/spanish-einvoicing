#!/usr/bin/env python3
#
# Copyright (C) 2026 Philip Helger (www.helger.com)
# philip[at]helger[dot]com
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""
Validates the generated test files with the ph-schematron CLI and compares the failed rule IDs of
every file with expected.json.

The CLI jar is taken from the environment variable PH_SCHEMATRON_CLI or, if it is not set, the newest
released ph-schematron-cli-*-shaded.jar in the local Maven repository.
"""

import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SCH_DIR = os.path.dirname(HERE)
SVRL_NS = '{http://purl.oclc.org/dsdl/svrl}'

SUITES = [('anexo-i', 'SPFE-AnexoI.sch'), ('anexo-ii', 'SPFE-AnexoII.sch')]


def _version_key(path):
    version = os.path.basename(os.path.dirname(path))
    return [int(p) for p in re.findall(r'\d+', version)]


def _find_cli():
    cli = os.environ.get('PH_SCHEMATRON_CLI')
    if cli:
        return cli
    pattern = os.path.expanduser('~/.m2/repository/com/helger/schematron/ph-schematron-cli/*/ph-schematron-cli-*-shaded.jar')
    jars = [j for j in glob.glob(pattern) if 'SNAPSHOT' not in j]
    if not jars:
        sys.exit('No ph-schematron-cli shaded jar found - set PH_SCHEMATRON_CLI')
    return max(jars, key=_version_key)


def _failed_ids(svrl_file):
    root = ET.parse(svrl_file).getroot()
    return sorted({e.get('id') for e in root.iter(SVRL_NS + 'failed-assert')} |
                  {e.get('id') for e in root.iter(SVRL_NS + 'successful-report')})


def main():
    cli = _find_cli()
    print('Using ' + cli)
    errors = 0
    total = 0
    for folder, sch in SUITES:
        test_dir = os.path.join(HERE, folder)
        with open(os.path.join(test_dir, 'expected.json'), encoding='utf-8') as f:
            expected = json.load(f)
        with tempfile.TemporaryDirectory() as svrl_dir:
            # The exit code is not used: the invalid test files make it fail on purpose
            proc = subprocess.run(['java', '-jar', cli, 'validate', '-q', '-s', os.path.join(SCH_DIR, sch),
                                   '--svrl-dir', svrl_dir, test_dir], capture_output=True, text=True)
            for name, ids in sorted(expected.items()):
                total += 1
                svrl = os.path.join(svrl_dir, name + '.svrl')
                if not os.path.isfile(svrl):
                    errors += 1
                    print('ERROR ' + folder + '/' + name + ': no SVRL written')
                    continue
                actual = _failed_ids(svrl)
                if actual != ids:
                    errors += 1
                    print('FAIL  ' + folder + '/' + name + ': expected ' + str(ids) + ', got ' + str(actual))
            if errors and proc.stderr.strip():
                print(proc.stderr.strip()[-4000:])
    print(str(total - errors) + ' of ' + str(total) + ' test files as expected')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
