# z_shipment_monitor: S/4HANA readiness

**10 confirmed: 1 High, 7 Medium, 2 Low.** Decide on line 20 first: it is a project decision, not a code fix.

| Line | Severity | Rule | Problem |
|---|---|---|---|
| 7 | High | SD-04 | A 1-character document category cuts off longer S/4HANA values. |
| 20, 25 | Medium | TM-01 | The report is built on classic shipments. If the project moves to SAP TM, `VTTK`/`VTTP` get no new data. |
| 20 | Medium | HANA-06 | Takes any 100 shipments, although the report promises recent ones. |
| 25, 29, 32 | Medium | HANA-02 | Up to 100 reads for shipments, then two more for every delivery. |
| 32 | Medium | SD-06 | `NAST` stays empty for documents that use the new output management. |
| 20, 25 | Low | HANA-04 | Reads every column; only a few are used. |

**Beyond the scan:** `gs_flow` and `lv_vstat` are never cleared. A delivery without goods
movement or output shows the values of the previous delivery.

## Proposed code

**If the project moves to SAP TM:** do not migrate this report. Rebuild it on freight orders, or
check first whether a standard TM worklist already covers it.

**If LE-TRA stays for now:** replace the two nested reads with one ordered join.

```abap
SELECT FROM vttk
         INNER JOIN vttp ON vttp~tknum = vttk~tknum
  FIELDS vttk~tknum, vttp~vbeln
  WHERE vttk~tplst = @p_tplst
  ORDER BY vttk~tknum DESCENDING, vttp~vbeln
  INTO TABLE @DATA(lt_shipment)
  UP TO 100 ROWS.
```

The limit now counts deliveries, not shipments. Type the document category as `vbfa-vbtyp_n`,
and read document flow and output status once for all deliveries.

## Verify in the system

Not run in an SAP system. Run a syntax check and ATC, and confirm the target transport solution and output management with the project.
