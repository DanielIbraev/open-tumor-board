# Tools worth using, and paywalled ones worth rebuilding

Picked for a one-day build with a free path. Check install names and endpoints before you depend on one; several of these are young.

## The framing tool: OpenScientist

Open source (Apache-2.0), from Berkeley Lab and the C-BRAIN consortium, published in Nature Medicine on 16 Nov 2026. Mahdi Moqri, who mentors this hack, is a co-author. It takes a question plus data, runs iterations of hypothesis and analysis, keeps a knowledge state, and writes an auditable report. It can run air-gapped on local weights, which is why it suits patient data.

- Repo: github.com/openscientist-io/openscientist. Hosted: openscientist.io (account needs admin approval).
- What we take: the structure. `otb/schema.py` mirrors its knowledge state, hypothesis status, provenance and negative-control ideas.
- Do not confuse it with theopenscientist.com, which is a separate closed product.

## Evidence: OpenEvidence and how to replace it

OpenEvidence is a clinical answer engine with citations, free to verified US clinicians, funded by pharma advertising. There is no public self-serve developer API: no keys, no SDK, no published pricing, and the docs portal sits behind a login. Reported enterprise API terms bar processing PHI. Unofficial MCP bridges that ride a logged-in session likely breach the terms. Do not use one, and never paste patient data into it.

Rebuild its core in an afternoon, which is what `otb/evidence/pubmed.py` does:

1. Retrieve: PubMed esearch, plus Europe PMC or PubTator3 if you want full text and entity annotations.
2. Ground: answer only from retrieved text, one citation per sentence.
3. Verify: esummary confirms the PMID exists, then check the quoted snippet appears verbatim in the abstract. Drop anything that fails and count the drops.
4. Grade: map PubMed publication types to a design badge (RCT, phase 1/2, retrospective, case report, review, guideline). This is the part most clones skip and the part a reviewer cares about.

Free alternatives for the retrieval half: NCBI E-utilities, Europe PMC REST, PubTator3, LitSense, Semantic Scholar (free key). PaperQA2 (Apache-2.0, FutureHouse) does full-text RAG with citations and contradiction checks if you want a deeper answer button. Consensus, Elicit and Scite are useful by hand for a sanity check, not as dependencies.

## Biomedical data through one interface

- **BioMCP** (genomoncology/biomcp, open source): one CLI and MCP server over PubMed, PubTator3, Europe PMC, ClinicalTrials.gov v2, ClinVar, gnomAD, CIViC, Cancer Genome Interpreter, OncoKB, cBioPortal, OpenFDA. The fastest way to add trials and variant knowledge. An NCBI key helps; the OncoKB demo token covers only a few genes.
- **ToolUniverse** (Zitnik lab, Harvard): 1,000+ biomedical tools over MCP. Heavier, but strong if you want many sources.
- **Biomni** (Stanford, Apache-2.0): 150 tools and a large data lake it downloads on first use. Too heavy for one day; the free hosted instance ended in March 2026.
- **K-Dense claude-scientific-skills** (MIT): 130+ Agent Skills for Claude Code (`npx skills add K-Dense-AI/claude-scientific-skills`). Install only what you need, such as scanpy and pydeseq2. The maintainers warn against installing all of them.

## Free APIs worth knowing, by job

| Job | Free option | Note |
|---|---|---|
| Literature | NCBI E-utilities, Europe PMC, PubTator3 | No key needed; a key raises the rate limit |
| Clinical trials | ClinicalTrials.gov API v2 | No key. TrialGPT (ncbi-nlp/TrialGPT) is the reference approach for criterion-level matching |
| Variant evidence | CIViC (open, CC0), OncoKB (free academic token, approval takes time), ClinVar | Compare by position and allele |
| Population context | cBioPortal API, GLASS (longitudinal glioma), TCGA, CGGA | For "how common is this" plots |
| Drug and gene | DGIdb, ChEMBL, Open Targets | Open |
| Pathways | Reactome, KEGG (license limits), MSigDB | For gene-set work |

## Per-problem toolkits

**Single cell** (tumor fuel, immune-cold): Scanpy and anndata; CellTypist for annotation; inferCNV or CopyKAT to separate malignant from normal cells; decoupleR or GSEApy for gene-set scores; LIANA for ligand-receptor. The folder already ships cell-type annotations, so start from those and check them rather than re-annotating from scratch.

**Imaging** (MRI over time): nibabel to read NIfTI; scipy.ndimage for masks and morphology; the folder's masks and `viewer_volumes.csv` as a baseline to check your numbers against. ANTsPy only if you need extra registration, which you should not, since the files are already on one grid. nnU-Net, HD-GLIO and MONAI bundles are the segmentation options if you want model-based volumes, but they need a GPU and setup time; a thresholded volume you validate against the existing volumes and the radiology reports is the one-day answer.

**Modeling cell response**: CellGemma (Google DeepMind, open weights, Apache-2.0, `google/cellgemma-e4b` on Hugging Face, one GPU). The case asks you to run its interferon controls first and report a clear no if it fails. A reported "it did not pass the controls" is a real contribution.

**Peptide and HLA work**: MHCflurry 2 (open, pip, `mhcflurry-downloads fetch`) and NetMHCpan (free for academic use, registration required) for class I; pVACtools as the full pipeline if someone on the team already knows it. The case notes the deeper half of that problem needs raw reads, which arrive after the event.

## Paywalled tools you can approximate

| Paywalled | What it gives | Free path for a day |
|---|---|---|
| OpenEvidence | Cited clinical answers | E-utilities + verbatim verification + design grading (above) |
| UpToDate | Clinical reference | Open guideline and review PDFs, cited explicitly |
| QIAGEN IPA, Ingenuity | Pathway and variant interpretation | Reactome, MSigDB, decoupleR, DGIdb |
| 10x Loupe | Interactive single cell | Scanpy plus a Streamlit page over precomputed results |
| Commercial MTB reporting | Structured molecular report | PCGR (open, Docker) or your own table from CIViC plus OncoKB |
| Scite | Citation context | Semantic Scholar citation contexts, or your own SUPPORT/REFUTE labels |

## Rules for all of these

Public strings only. Gene names, variant names already published on openastrocytoma.com, drug names, disease terms. Never patient values, dates, sample IDs or note text, to any of them.
