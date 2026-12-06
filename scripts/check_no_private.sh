#!/usr/bin/env bash
# Pre-commit guard: blocks patient data, imaging, sequencing, single-cell files and secrets.
# Install:  cp scripts/check_no_private.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
files=$(git diff --cached --name-only --diff-filter=ACMR)
bad=$(printf '%s\n' "$files" | grep -Ei '(^|/)private/|(^|/)data/|\.env($|\.)|\.(nii|nii\.gz|dcm|dicom|nrrd|mha|mgz|bam|bai|cram|crai|sam|fastq|fq|vcf|gvcf|bcf|maf|cns|cnr|seg|h5|h5ad|hdf5|mtx|loom|cloupe|jsonl|rds|rdata|rda|pkl|mp4|zip)(\.gz)?$|credentials.*\.json|token.*\.json' | grep -v '\.env\.example$' | grep -v '\.gitkeep$')
if [ -n "$bad" ]; then
  echo "BLOCKED by scripts/check_no_private.sh. These look like patient data or secrets:"
  printf '%s\n' "$bad"
  echo "Unstage with: git restore --staged <file>"
  exit 1
fi
# size guard: nothing over 5 MB (derived results should be small tables and figures)
for f in $files; do
  if [ -f "$f" ] && [ "$(wc -c < "$f")" -gt 5242880 ]; then
    echo "BLOCKED: $f is over 5 MB. Derived results should be small. Check it is not raw data."; exit 1
  fi
done
exit 0
