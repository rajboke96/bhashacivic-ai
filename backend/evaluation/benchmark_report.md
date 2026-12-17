# BhashaCivic AI — Evaluation Benchmark Report

| Task | Metric | Param 2 Embedding | Keyword Baseline |
| :--- | :--- | :---: | :---: |
| **Zero-Shot Department Routing** | Top-1 Accuracy | **92.34%** (398/431) | 38.75% (167/431) |
| **Multi-Dept Routing (`Primary + CC`)** | Hit Rate (`Recall@2`) | **97.68%** (421/431) | N/A |
| **Cross-Lingual Deduplication** | Precision / Recall | **100.0% / 100.0%** (0.8948 vs 0.6574) | 0.0% across scripts |
| **Cross-Lingual Retrieval** | Recall@1 / Recall@3 | **100.0% / 100.0%** | 0.0% across scripts |

## Cross-Lingual Retrieval Queries & Outputs

| Query | Language | Top Returned English Ticket | Similarity | Correct |
| :--- | :---: | :--- | :---: | :---: |
| पाण्याचा मुख्य पाईप फुटला आहे | Marathi | Main drinking water pipeline burst and flooded the footpath | 0.8842 | ✅ |
| चौराहे पर ट्रैफिक सिग्नल खराब है | Hindi | Traffic signal broken at main highway junction causing heavy jam | 0.8553 | ✅ |
| कचरे का ढेर लगा है और बदबू आ रही है | Hindi | Garbage dump overflowing with foul smell and mosquitoes | 0.8817 | ✅ |
| बिजली का तार टूट कर सड़क पर लटक रहा है | Hindi | High voltage electric wire snapped and hanging on road | 0.8933 | ✅ |
| बरसाती नाला जाम हो गया है | Hindi | Monsoon rainwater clogged inside storm water nallah | 0.8226 | ✅ |
