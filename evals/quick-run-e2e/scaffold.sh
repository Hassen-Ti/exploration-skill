#!/bin/bash
# Runs in the empty workspace of the eval: puts the files under test there.
cp -r "$(dirname "${BASH_SOURCE[0]}")/fixture/." .
