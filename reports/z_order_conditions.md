# z_order_conditions: S/4HANA readiness

**4 confirmed: 1 High, 3 Low.** Fix line 21 first: the total misses new orders.

| Line | Severity | Rule | Problem |
|---|---|---|---|
| 7 | Low | SYN-01 | `TABLES vbak` is not needed. |
| 17 | Low | HANA-04 | Reads every `VBAK` column; only `KNUMV` is used. |
| 21 | High | SD-01 | `KONV` is not filled for new pricing documents. |
| 21 | Low | HANA-04 | Reads every condition column; only `KWERT` is used. |

**Beyond the scan:** the total adds amounts in different document currencies, and it
includes inactive conditions (`KINAK`). Decide with the business whether that is intended.

## Proposed code

```abap
SELECT FROM vbak
         INNER JOIN prcd_elements AS cond ON cond~knumv = vbak~knumv
  FIELDS vbak~waerk, SUM( cond~kwert ) AS total
  WHERE vbak~erdat = @p_erdat
    AND cond~kschl = @p_kschl
    AND cond~kinak = @space
  GROUP BY vbak~waerk
  INTO TABLE @DATA(lt_total).
```

This returns one total per currency and skips inactive conditions, so it changes behaviour on purpose.

## Verify in the system

Not run in an SAP system. Run a syntax check and ATC, then reconcile one day against the order pricing screens.
