# Rules and replacements

Confirm availability in the target release: released CDS views differ by version.

| Rule | Classic code | In S/4HANA |
|---|---|---|
| SD-01 | `KONV` | Read `PRCD_ELEMENTS` (same key idea: `KNUMV`, `KPOSN`). Check amount field lengths. |
| SD-02 | `VBUK`, `VBUP` | Header status is in `VBAK`, `LIKP`, `VBRK`; item status in `VBAP`, `LIPS`. Example: `VBUK-WBSTK` becomes `LIKP-WBSTK`. |
| SD-03 | `KNKK` | SAP Credit Management (FSCM). Needs a functional decision, not a table swap. |
| MM-01 | `MSEG`, `MKPF` | Reads still work through compatibility views. For new code prefer the CDS view `I_MaterialDocumentItem_2`. |
| FI-01 | `BSIS`, `BSAS`, `BSID`, `BSAD`, `BSIK`, `BSAK`, `GLT0`, `FAGLFLEXT` | Reads still work through compatibility views. For new code read `ACDOCA` through a released CDS view. |
| DB-01 | Direct writes to the tables above | Not supported. Post through a BAPI, for example `BAPI_GOODSMVT_CREATE`. |
| BP-01 | `XD01`, `XK01`, `FD01`, `VD01`, ... | Transaction `BP`; for mass maintenance `CL_MD_BP_MAINTAIN`. |
| MAT-01 | 18-character material fields | Type with the data element `MATNR`. Check file and interface layouts too. |
| HANA-01 | `BINARY SEARCH` or `DELETE ADJACENT DUPLICATES` on unsorted data | HANA returns rows in no guaranteed order. Add `ORDER BY` or `SORT`, or use a sorted/hashed table. |
| HANA-02 | `SELECT` in a loop | One `SELECT` with a join, or a set-based read before the loop. |
| HANA-03 | Unchecked `FOR ALL ENTRIES` | An empty driver table drops the whole `WHERE` clause. Check it first, or use a join. |
| HANA-04 | `SELECT *` | List the needed columns; HANA is a column store. |
| HANA-05 | `EXEC SQL`, `%_HINTS` | ABAP SQL, CDS or AMDP. |
| SYN-01 | Header lines, `OCCURS`, `TABLES`, `MOVE`, `CALL METHOD` | Modern ABAP syntax. |
