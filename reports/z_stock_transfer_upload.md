# z_stock_transfer_upload: S/4HANA readiness

**9 confirmed: 2 High, 4 Medium, 3 Low.** Fix lines 27 and 28 first: nothing is posted, yet the delivery is changed.

| Line | Severity | Rule | Problem |
|---|---|---|---|
| 14 | Medium | SEC-03 | Access depends on a user name instead of an authorization. |
| 18 | Low | API-01 | `GUI_UPLOAD` is superseded by `CL_GUI_FRONTEND_SERVICES`. |
| 25, 30 | Low | SYN-01 | `REFRESH` and `ADD` are obsolete. |
| 27 | High | TX-01 | `MB1B` is replaced by `MIGO`, so the batch input no longer posts. |
| 27 | Medium | SEC-01 | No authority check for the called transaction. |
| 28 | High | DB-02 | Writes directly to `LIKP`, without checks or change documents. |
| 28 | Medium | HANA-08 | One database write per line. |
| 29 | Medium | HANA-07 | A failure halfway leaves the file partly processed, with no restart point. |

**Beyond the scan:** the result of `CALL TRANSACTION` is never checked, so failed lines are
counted as processed. `lv_line(10)` also ends in a runtime error when a line has fewer than 10 characters.

## Proposed code

Post with the BAPI and commit only what succeeded:

```abap
CALL FUNCTION 'BAPI_GOODSMVT_CREATE'
  EXPORTING
    goodsmvt_header  = ls_header
    goodsmvt_code    = ls_code        " gm_code = '04', transfer posting
  IMPORTING
    materialdocument = lv_document
  TABLES
    goodsmvt_item    = lt_item
    return           = lt_return.

IF line_exists( lt_return[ type = 'E' ] ) OR line_exists( lt_return[ type = 'A' ] ).
  CALL FUNCTION 'BAPI_TRANSACTION_ROLLBACK'.
  lv_failed += 1.
ELSE.
  CALL FUNCTION 'BAPI_TRANSACTION_COMMIT' EXPORTING wait = abap_true.
  lv_posted += 1.
ENDIF.
```

Here one commit per document is intended. Change the delivery through its own API, and only after the
posting succeeded. Replace the user check with an `AUTHORITY-CHECK` on a suitable object.

## Verify in the system

Not run in an SAP system. Run a syntax check and ATC, then test a file with one valid, one invalid and one short line.
