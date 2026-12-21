# Rules and replacements

Confirm every replacement in the target release. Released CDS views for common tables are in
[successors.json](successors.json), taken from SAP's public release data.

## Changed data model

| Rule | Classic code | In S/4HANA |
|---|---|---|
| SD-01 | `KONV` | Read `PRCD_ELEMENTS` (`KNUMV`, `KPOSN`). Check amount field lengths. |
| SD-02 | `VBUK`, `VBUP` | Header status is in `VBAK`, `LIKP`, `VBRK`; item status in `VBAP`, `LIPS`. Example: `VBUK-WBSTK` becomes `LIKP-WBSTK`. |
| SD-03 | `KNKK`, `S066`, `S067` | SAP Credit Management (FSCM). Needs a functional decision, not a table swap. |
| SD-04 | 1-character document category | Type with the DDIC field, for example `VBAK-VBTYP`. Check interfaces and comparisons too. |
| SD-05 | `VAKPA`, `VAPMA`, `VLKPA`, `VLPMA`, `VRKPA`, `VRPMA` | Read the document tables (`VBAK`/`VBAP`, `LIKP`/`LIPS`, `VBRK`/`VBRP`). |
| SD-06 | `NAST` | Still used with classic output control. Ask which output management each document type uses. |
| MM-01 | `MSEG`, `MKPF` | Reads still work through compatibility views. For new code prefer `I_MaterialDocumentItem_2`. |
| FI-01 | `BSIS`, `BSAS`, `BSID`, `BSAD`, `BSIK`, `BSAK`, `GLT0`, `FAGLFLEXT` | Reads still work through compatibility views. For new code use a released CDS view on the journal entry. |
| FI-02 | `ANLC`, `ANEP`, `ANEK`, `ANEA`, `ANLP` | Asset values are in `ACDOCA`. Reads go through compatibility views; check statistical and planned values. |
| CO-01 | `COEP`, `COSP`, `COSS` | Actual postings are in `ACDOCA`. Check value types: not every CO posting moved. |
| TM-01 | `VTTK`, `VTTP`, `VTTS`, `VFKP` | LE-TRA is compatibility scope with limited usage rights. Plan the move to SAP TM freight orders. |
| WM-01 | `LTAK`, `LTAP`, `LQUA`, `LAGP` | LE-WM is compatibility scope with limited usage rights. Plan the move to SAP EWM. |
| MAT-01 | 18-character material fields | Type with the data element `MATNR`. Check file and interface layouts too. |

## Writes, transactions and APIs

| Rule | Classic code | In S/4HANA |
|---|---|---|
| DB-01 | Direct writes to replaced tables | Not supported. Post through a BAPI, for example `BAPI_GOODSMVT_CREATE`. |
| DB-02 | Direct writes to other SAP tables | Use the BAPI or released API of the business object. Direct writes skip checks, change documents and follow-up updates. |
| BP-01 | `XD01`, `XK01`, `FD01`, `VD01`, ... and their BAPIs | Transaction `BP`; for mass maintenance `CL_MD_BP_MAINTAIN`. |
| TX-01 | `MB1A`, `MB1B`, `ME21`, `KA01`, `FD32`, ... | The scanner names the successor. Replace batch input with a BAPI instead of recording the new transaction. |
| API-01 | Obsolete function modules | The scanner names the successor. |
| API-02 | `RFC_READ_TABLE` | A released CDS view exposed as OData, or a purpose-built remote function with its own authorization check. |

## HANA behaviour and performance

| Rule | Problem | Fix |
|---|---|---|
| HANA-01 | `BINARY SEARCH` or `DELETE ADJACENT DUPLICATES` on unsorted data | HANA returns rows in no guaranteed order. Add `ORDER BY` or `SORT`, or use a sorted/hashed table. |
| HANA-02 | `SELECT` in a loop | One `SELECT` with a join, or a set-based read before the loop. |
| HANA-03 | Unchecked `FOR ALL ENTRIES` | An empty driver table drops the whole `WHERE` clause. Check it first, or use a join. |
| HANA-04 | `SELECT *` | List the needed columns; HANA is a column store. |
| HANA-05 | `EXEC SQL`, `%_HINTS` | ABAP SQL, CDS or AMDP. |
| HANA-06 | `UP TO n ROWS` without `ORDER BY` | Add the `ORDER BY` that defines which rows are wanted. |
| HANA-07 | `COMMIT WORK` in a loop | Commit once per logical unit of work. One commit per document can be correct: check restart behaviour. |
| HANA-08 | Database write in a loop | Collect the rows and write once `FROM TABLE`. |

## Security

| Rule | Problem | Fix |
|---|---|---|
| SEC-01 | `CALL TRANSACTION` without authority check addition | Add `WITH AUTHORITY-CHECK` and handle `CX_SY_AUTHORIZATION_ERROR`. |
| SEC-02 | Dynamic SQL or `GENERATE SUBROUTINE POOL` | Validate with `CL_ABAP_DYN_PRG`, or use static code. |
| SEC-03 | Hard-coded user name | Use an authorization object. |
| SEC-04 | `CLIENT SPECIFIED` | Remove it unless cross-client access is really intended. |

## Modern ABAP

| Rule | Problem | Fix |
|---|---|---|
| SYN-01 | Header lines, `OCCURS`, `TABLES`, `MOVE`, `CALL METHOD`, `REFRESH`, `ADD ... TO` | Modern ABAP syntax. |
| CLEAN-01 | Direct read of an SAP table (only with `--clean-core`) | Use the released CDS view named by the scanner. Field names differ, so map them in the system. |
