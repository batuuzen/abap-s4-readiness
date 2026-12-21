*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Uploads stock transfers and posts them through batch input.
*&---------------------------------------------------------------------*
REPORT z_stock_transfer_upload.

DATA: lt_file  TYPE STANDARD TABLE OF string,
      lv_line  TYPE string,
      lt_bdc   TYPE STANDARD TABLE OF bdcdata,
      lv_count TYPE i.

PARAMETERS p_file TYPE string LOWER CASE OBLIGATORY.

IF sy-uname <> 'BATCHUSER'.
  MESSAGE 'Not allowed' TYPE 'E'.
ENDIF.

CALL FUNCTION 'GUI_UPLOAD'
  EXPORTING
    filename = p_file
  TABLES
    data_tab = lt_file.

LOOP AT lt_file INTO lv_line.
  REFRESH lt_bdc.
  PERFORM fill_bdc USING lv_line.
  CALL TRANSACTION 'MB1B' USING lt_bdc MODE 'N'.
  UPDATE likp SET lifex = lv_line WHERE vbeln = lv_line(10).
  COMMIT WORK.
  ADD 1 TO lv_count.
ENDLOOP.
WRITE: / 'Lines processed:', lv_count.

FORM fill_bdc USING iv_line TYPE string.
  DATA ls_bdc TYPE bdcdata.
  ls_bdc-fnam = 'MSEG-MATNR'.
  ls_bdc-fval = iv_line.
  APPEND ls_bdc TO lt_bdc.
ENDFORM.
