# z_delivery_status: S/4HANA readiness

**4 confirmed: 3 High, 1 Medium.** Fix line 35 first: the report can show wrong results without any error.

| Line | Severity | Rule | Problem |
|---|---|---|---|
| 28 | High | HANA-03 | If no delivery is found, the empty driver table drops the `WHERE` clause and all customers are read. |
| 35 | High | SD-02 | `VBUK` is not filled for new deliveries. The status stays initial, so completed deliveries are listed as open. |
| 35 | Medium | HANA-02 | One database call per delivery. |
| 41 | High | HANA-01 | `BINARY SEARCH` on unsorted data can miss customers, leaving names empty. |

## Proposed code

One join replaces both selects, the loop read and the binary search. See
[z_modern_example.abap](../samples/z_modern_example.abap):

```abap
SELECT FROM likp
         LEFT OUTER JOIN kna1 ON kna1~kunnr = likp~kunnr
  FIELDS likp~vbeln, kna1~name1
  WHERE likp~vstel = @p_vstel
    AND likp~wbstk <> 'C'
  ORDER BY likp~vbeln
  INTO TABLE @DATA(lt_open).
```

## Verify in the system

Not run in an SAP system. Run a syntax check and ATC, then compare old and new lists for one shipping point.
