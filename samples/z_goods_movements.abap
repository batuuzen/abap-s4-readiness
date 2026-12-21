*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Exports goods issues of a plant and opens customer maintenance.
*&---------------------------------------------------------------------*
REPORT z_goods_movements.

DATA: BEGIN OF gt_export OCCURS 0,
        matnr(18) TYPE c,
        menge     TYPE mseg-menge,
      END OF gt_export.

PARAMETERS: p_werks TYPE mseg-werks OBLIGATORY,
            p_mjahr TYPE mseg-mjahr OBLIGATORY,
            p_cust  AS CHECKBOX.

SELECT matnr menge FROM mseg
  INTO TABLE gt_export
  WHERE werks = p_werks
    AND mjahr = p_mjahr
    AND bwart = '601'.

DELETE ADJACENT DUPLICATES FROM gt_export COMPARING matnr.

LOOP AT gt_export.
  WRITE: / gt_export-matnr, gt_export-menge.
ENDLOOP.

IF p_cust = 'X'.
  CALL TRANSACTION 'XD02'.
ENDIF.
