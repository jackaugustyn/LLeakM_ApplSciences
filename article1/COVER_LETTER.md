Dear Editors of *Applied Sciences* and Guest Editors of the Special Issue “Recent Advances in Security and Privacy Protection for Large Language Models”,

Please consider our manuscript, “Lexical Reconstruction from Instrumented LLM Token-Length Traces: Reference Validation and Defense Evaluation”, for publication as an Article in *Applied Sciences* (ISSN 2076-3417), Section Computing and Artificial Intelligence, Special Issue “Recent Advances in Security and Privacy Protection for Large Language Models” (submission deadline 20 April 2027).

The manuscript tests a fixed T5 reconstructor on checked application-layer token-length traces. It reports 6000 reconstructions. On 300 aligned prompts per model, five archived-reference cohorts have mean term-frequency cosine scores of 0.509–0.577. TinyLlama and Phi-3.5-mini, scored against full-sequence references, have means of 0.468 and 0.527. In two-model pilots, four of six partial-ablation contrasts remain significant after Holm correction, and neither cross-prompt contrast is conclusive. Five framing changes lower the frozen reconstructor’s mean scores by 43.8–89.6%. With five decoder seeds, a local empirical maximum-a-posteriori length inverse recovers much of that loss for bucketing and batching. What is decoded, and how much of each trace fits in the encoder, differs across experiments.

These lexical results show that both the traces and the references have to be checked. They do not measure semantic disclosure, and they do not show passive extraction from encrypted traffic. The observation is an instrumented log, not a packet capture.

The public source history of the earlier code is https://github.com/jackaugustyn/LLeakM. This repository is https://github.com/jackaugustyn/LLeakM_ApplSciences. It contains the current manuscript, the campaign source, and the paired tests for the trace controls and framing changes. The frozen reconstruction archive is attached to the repository release, because the file exceeds GitHub's limit of 100 MB for one git object. The archive includes a CPU verifier. The manuscript copy inside that archive is the 2 November 2026 snapshot; the file to review is `article1/template.pdf` in this repository. The archive filename is not a DOI.

Paweł Augustynowicz (pawel.augustynowicz@wat.edu.pl) and Szymon Jędrzejczak (szymon.jedrzejczak@wat.edu.pl), Faculty of Cybernetics, Military University of Technology, Warsaw, Poland, are the corresponding authors.

Thank you for considering our manuscript.

Sincerely,

Paweł Augustynowicz
Faculty of Cybernetics
Military University of Technology
gen. Sylwestra Kaliskiego 2
00-908 Warsaw, Poland
pawel.augustynowicz@wat.edu.pl

Szymon Jędrzejczak
Faculty of Cybernetics
Military University of Technology
gen. Sylwestra Kaliskiego 2
00-908 Warsaw, Poland
szymon.jedrzejczak@wat.edu.pl
