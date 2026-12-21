# z_goods_movements: S/4HANA readiness

**6 confirmed: 3 High, 2 Medium, 1 Low.** Fix lines 7 and 22 first: they corrupt the export.

| Line | Severity | Rule | Problem |
|---|---|---|---|
| 7 | High | MAT-01 | An 18-character field cuts off long material numbers. |
| 7 | Low | SYN-01 | `OCCURS` creates an obsolete header line. |
| 16 | Medium | MM-01 | `MSEG` is read through a compatibility view. |
| 22 | High | HANA-01 | Duplicates are only removed when they happen to be adjacent, so the result can vary. |
| 29 | High | BP-01 | `XD02` is replaced by Business Partner maintenance. |
| 29 | Medium | SEC-01 | The call does not check whether the user may start the transaction. |

**Beyond the scan:** removing duplicates by material also throws away the quantity of every
other movement. The report most likely needs a sum per material.

## Proposed code

```abap
SELECT FROM mseg
  FIELDS matnr, meins, SUM( menge ) AS menge
  WHERE werks = @p_werks
    AND mjahr = @p_mjahr
    AND bwart = '601'
  GROUP BY matnr, meins
  ORDER BY matnr, meins
  INTO TABLE @DATA(lt_export).

IF p_cust = 'X'.
  TRY.
      CALL TRANSACTION 'BP' WITH AUTHORITY-CHECK.
    CATCH cx_sy_authorization_error.
      MESSAGE 'No authorization for transaction BP' TYPE 'I'.
  ENDTRY.
ENDIF.
```

This fixes the results first and still reads the compatibility view. As a next step,
move to `I_MaterialDocumentItem_2` if it is available in the target release.

## Verify in the system

Not run in an SAP system. Run a syntax check and ATC, compare totals with MB51, and confirm that receivers of the export accept 40-character materials.
