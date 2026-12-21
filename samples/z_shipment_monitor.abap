*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Lists recent shipments with their deliveries and output status.
*&---------------------------------------------------------------------*
REPORT z_shipment_monitor.

DATA: BEGIN OF gs_flow,
        vbeln    TYPE vbfa-vbeln,
        vbtyp(1) TYPE c,
      END OF gs_flow.

DATA: lt_vttk  TYPE STANDARD TABLE OF vttk,
      ls_vttk  TYPE vttk,
      lt_vttp  TYPE STANDARD TABLE OF vttp,
      ls_vttp  TYPE vttp,
      lv_vstat TYPE nast-vstat.

PARAMETERS p_tplst TYPE vttk-tplst OBLIGATORY.

SELECT * FROM vttk UP TO 100 ROWS
  INTO TABLE lt_vttk
  WHERE tplst = p_tplst.

LOOP AT lt_vttk INTO ls_vttk.
  SELECT * FROM vttp INTO TABLE lt_vttp
    WHERE tknum = ls_vttk-tknum.

  LOOP AT lt_vttp INTO ls_vttp.
    SELECT SINGLE vbeln vbtyp_n FROM vbfa INTO gs_flow
      WHERE vbelv = ls_vttp-vbeln
        AND vbtyp_n = 'R'.
    SELECT SINGLE vstat FROM nast INTO lv_vstat
      WHERE objky = ls_vttp-vbeln.
    WRITE: / ls_vttk-tknum, ls_vttp-vbeln, gs_flow-vbeln, lv_vstat.
  ENDLOOP.
ENDLOOP.
