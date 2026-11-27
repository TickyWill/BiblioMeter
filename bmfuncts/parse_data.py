"""Module of functions for parsing data using the `BiblioParsing` package.
"""

__all__ = ['build_and_save_dedup_db_ids',
           'compute_dedup_pub_number',
           'convert_parsing_keys_to_bm',
           'deduplicate_parsing',
           'rawdata_parsing',
           'read_parsing_dict',
           'revers_parsing_keys_to_bp',
           'set_rawdata',
          ]


# Standard library imports
import os
import shutil
from pathlib import Path

# 3rd party imports
import pandas as pd
from bpfuncts import biblio_parser as bp_biblio_parser
from bpfuncts import concatenate_parsing as bp_concatenate_parsing
from bpfuncts import deduplicate_parsing as bp_deduplicate_parsing

# local imports
import bmfuncts.pub_globals as bm_pg
from bmfuncts.config_utils import set_rawdata_and_parsing_paths
from bmfuncts.correct_parsing import build_and_save_unknown_country_data
from bmfuncts.correct_parsing import correct_parsing
from bmfuncts.save_final_results import save_db_ids_data
from bmfuncts.save_final_results import save_fails_dict
from bmfuncts.save_final_results import save_parsing_dict
from bmfuncts.save_final_results import save_rawdata_correction
from bmfuncts.useful_functs import concat_dfs
from bmfuncts.useful_functs import print_step_text
from bmfuncts.useful_functs import print_step_title


def _set_shared_extract_info(wf_path):
    """Sets folders and files information shared by all rawdata extractions.

    Args:
        wf_path (path): The path to the working folder.
    Returns:
        (tup): Composed of the full path to the folder where the files of the extracted \
        rawdata are available and of the folder name where the empty files required for \
        specific datatypes (ex: using "WoS" datatype requires empty files for Scopus rawdata).
    """
    # Setting useful aliases independant from database
    extract_main_folder = bm_pg.ARCHI_EXTRACT["root"]
    empty_file_folder = bm_pg.ARCHI_EXTRACT["empty-file folder"]

    # Setting useful paths independant from database
    extract_main_folder_path = wf_path / Path(extract_main_folder)
    return extract_main_folder_path, empty_file_folder


def _set_scopus_extract_info(wf_path, extract_main_folder_path, datatype):
    """Builds the path to the available extracted rawdata for Scopus and the file 
    names ending that are specific to the data type.

    It also builds the paths to the categories' files. 
    The dict built is keyed by ['extract_folder_path', 'cat_files_paths',
    'file_end', 'bck_file_end', 'file_extent'].

    Args:
        wf_path (path): The path to the working folder.
        extract_main_folder_path (path): The full path to the folder \
        where the files of the extracted rawdata are available.
        datatype (str): The data type of data combination type \
        from databases.
        database (str): The database selected for the analysis.
    Returns:
        (tup): Composed of the built paths (list of paths), of \
        the file name ending (str) and of the extend of the rawdata files.
    """
    # Setting useful globals' aliases
    database = bm_pg.SCOPUS
    scopus_folder = bm_pg.ARCHI_EXTRACT[database]["root"]
    scopus_file_base = bm_pg.ARCHI_EXTRACT[database][datatype]
    scopus_bck_file_base = bm_pg.ARCHI_EXTRACT[database][bm_pg.DATATYPE_LIST[0]]
    scopus_file_extent = bm_pg.ARCHI_EXTRACT[database]["file_extent"]

    # Setting useful paths
    scopus_folder_path = extract_main_folder_path / Path(scopus_folder)
    scopus_cat_folder_path = scopus_folder_path / Path(bm_pg.ARCHI_EXTRACT["categories"])
    scopus_cat_codes_path = scopus_cat_folder_path / Path(bm_pg.SCOPUS_CAT_CODES)
    scopus_journals_issn_cat_path = scopus_cat_folder_path / Path(bm_pg.SCOPUS_JOURNALS_ISSN_CAT)

    # Setting specific parameters for file names building
    scopus_file_end = scopus_file_base + scopus_file_extent
    scopus_bck_file_end = scopus_bck_file_base + scopus_file_extent

    scopus_info_dict = {'extract_folder_path': scopus_folder_path,
                        'cat_files_paths'    : [scopus_cat_codes_path, scopus_journals_issn_cat_path],
                        'file_end'           : scopus_file_end,
                        'bck_file_end'       : scopus_bck_file_end,
                        'file_extent'        : scopus_file_extent,
                       }
    return scopus_info_dict


def _set_wos_extract_info(wf_path, extract_main_folder_path, datatype):
    """Builds the path to the available extracted rawdata for WoS and the file 
    names ending that are specific to the data type.

    The dict built is keyed by ['extract_folder_path', 'cat_files_paths',
    'file_end', 'bck_file_end', 'file_extent'].

    Args:
        wf_path (path): The path to the working folder.
        datatype (str): The data type of data combination-type.
        database (str): The database selected for the analysis.
    Returns:
        (dict): The built dict.
    """
    # Setting useful globals' aliases
    database = bm_pg.WOS
    wos_folder = bm_pg.ARCHI_EXTRACT[database]["root"]
    wos_file_base = bm_pg.ARCHI_EXTRACT[database][datatype]
    wos_file_extent = bm_pg.ARCHI_EXTRACT[database]["file_extent"]

    # Setting useful paths
    wos_folder_path = extract_main_folder_path / Path(wos_folder)

    # Setting specific parameters for file names building
    wos_file_end = wos_file_base + wos_file_extent

    wos_info_dict = {'extract_folder_path': wos_folder_path,
                     'cat_files_paths'    : [],
                     'file_end'           : wos_file_end,
                     'bck_file_end'       : wos_file_end,
                     'file_extent'        : wos_file_extent,
                    }

    return wos_info_dict


def _set_extract_info(wf_path, datatype, database):
    """Builds the folders and files information giving access to the extracted 
    rawdata from a database.

    This is done through the `_set_shared_extract_info`, `_set_scopus_extract_info` 
    and `_set_wos_extract_info` internal functions.

    Args:
        wf_path (path): The path to the working folder.
        datatype (str): The data type of data combination type \
        from databases.
        database (str): The database selected for the analysis.
    Returns:
        (dict): The built dict.
    """
    extract_main_folder_path, empty_file_folder = _set_shared_extract_info(wf_path)
    if database==bm_pg.SCOPUS:
        extract_info_dict = _set_scopus_extract_info(wf_path, extract_main_folder_path, datatype)
    if database==bm_pg.WOS:
        extract_info_dict = _set_wos_extract_info(wf_path, extract_main_folder_path, datatype)
    extract_info_dict['empty_file_folder'] = empty_file_folder
    return extract_info_dict


def _get_extract_file_path(extract_info_dict, extract_folder_name=None):
    """Selects the first file ending with the extract_info_dict['file_end'] value.

    This is done through the following steps:
    1. Lists all the files with this ending present in the folder targeted \
    by "extract_folder_path" and all the files ending with \
    the extract_info_dict['bck_file_end'] value as backup rawdata;
    2. Select the first in the list if the list is not empty.
    If no file is found, the path is set to None or to the available backup rawdata.

    Args:
        extract_info_dict (dict): The folders and files information giving access \
        to the extracted rawdata as built through the `_set_extract_info` internal function.
        extract_folder_name (str): The name of the folder where the extracted rawdata \
        file should be available (Optional, default=extract_info_dict['empty_file_folder']).
    Returns:
        (tup): Composed of the full path targeting the file found and selected and of \
        the status (bool) of setting backup rawdata.
    """
    rawdata_file_end = extract_info_dict['file_end']
    rawdata_bck_file_end = extract_info_dict['bck_file_end']
    if not extract_folder_name:
        extract_folder_name = extract_info_dict['empty_file_folder']
    extract_root_path = extract_info_dict['extract_folder_path']

    extract_folder_path = extract_root_path / Path(extract_folder_name)
    files_list = []
    bck_files_list = []
    bck_status = False
    for file in os.listdir(extract_folder_path):
        if file.endswith(rawdata_file_end):
            files_list.append(file)
        if file.endswith(rawdata_bck_file_end):
            bck_files_list.append(file)
    if files_list:
        extract_file_path = extract_folder_path / Path(files_list[0])
    else:
        extract_file_path = None
        if bck_files_list:
            extract_file_path = extract_folder_path / Path(bck_files_list[0])
            bck_status = True
    return extract_file_path, bck_status


def _set_year_rawdata(wf_path, database, rawdata_file_extent, extract_file_path, year):
    """Copies the extracted-rawdata file found to the rawdata working-folder for a corpus year.

    The rawdata working-folder is set through the `set_rawdata_and_parsing_paths` function \
    imported from the `bmfuncts.config_utils` module.

    Args:
        wf_path (path): The path to the working folder.
        database (str): The database selected for the analysis.
        rawdata_file_extent (str): The extend of the rawdata files.
        extract_file_path (path): The full path to the extracted-rawdata file.
        year (str): The 4-digit year of the corpus.
    """
    rawdata_path_dict, _ = set_rawdata_and_parsing_paths(wf_path, year, bm_pg.BDD_LIST)
    rawdata_path = rawdata_path_dict[database]
    if os.path.exists(rawdata_path):
        for item in os.listdir(rawdata_path):
            if item.endswith(rawdata_file_extent):
                os.remove(os.path.join(rawdata_path, item))
    else:
        os.makedirs(rawdata_path)
    shutil.copy2(extract_file_path, rawdata_path)


def _set_database_rawdata(database, empty_file_datatype, set_rawdata_params):
    """Sets the rawdata to be used for the selected data type.

    First, the folders and files information giving access to the extracted rawdata \
    is built through the `_set_extract_info` internal function.
    For each corpus year, it proceeds through the following steps:
    1. The full path to the extracted rawdata for the year is set through the \
    `_get_extract_file_path` internal function (when the data type is restricted \
    to one of the possible database, the full path is set for the empty file);
    2. The available extracted-rawdata file is copied to the rawdata working-folder \
    through the `_set_year_rawdata` internal function.
    The user is informed if any rawdata is missing (analysis launch will be aborted) \
    or if backup rawdata have been set.

    Args:
        database (str): The database selected for the analysis.
        empty_file_datatype (str): The data type case for which the rawdata \
        should be set to empty for the selected database.
        set_rawdata_params (list): Composed of the list of corpus years (4-digits str), \
        of the prints parameters (list), of the path to the working folder and \
        of the data type (str) of data-combination.
    Returns:
        (tup): Composed of the path to the root folder of the extracted rawdata \
        for the selected database, of the missing rawdata (list) and of the backup rawdata (list).
    """
    # Setting parameters value from 'set_rawdata_params'
    years_list, print_params, wf_path, datatype = set_rawdata_params

    print_step_text(f"\nSetting rawdata for {database}", print_params)

    # Getting database extractions info
    extract_info_dict = _set_extract_info(wf_path, datatype, database)
    extract_root_path = extract_info_dict['extract_folder_path']
    rawdata_file_extent = extract_info_dict['file_extent']

    extract_file_path, bck_status = _get_extract_file_path(extract_info_dict)
    missing_rawdata = []
    bck_rawdata = []
    for year in years_list:
        if datatype!=empty_file_datatype:
            extract_file_path, bck_status = _get_extract_file_path(extract_info_dict,
                                                                   extract_folder_name=year)

        # Checking availability of year's rawdata
        if extract_file_path:
            _set_year_rawdata(wf_path, database, rawdata_file_extent, extract_file_path, year)
        else:
            missing_rawdata.append(year)
        if bck_status:
            bck_rawdata.append(year)
    if missing_rawdata:
        step_txt = (f"{bm_pg.TAB}- Try cancelled because rawdata are missing in "
                    f"for {missing_rawdata}")
    elif bck_rawdata:
        step_txt = (f"{bm_pg.TAB}- Succeeded to set rawdata for all corpus-years "
                    f"but with backup rawdata for {bck_rawdata}")
    else:
        step_txt = f"{bm_pg.TAB}- Succeeded to set rawdata for all corpus-years"
    print_step_text(step_txt, print_params)
    return extract_root_path, missing_rawdata, bck_rawdata


def set_rawdata(set_rawdata_params):
    """ Tries to set the rawdata in the rawdata working folder according \
    to the selected type of data-combination.

    Args:
        set_rawdata_params (list): Composed of the list of corpus years (4-digits str), \
        of the prints parameters (list), of the path to the working folder and \
        of the data type (str) of data-combination.
    Returns:
        (tup):  Composed of the built dict of backup rawdata, of the built dict \
        of missing rawdata and of the status (bool) of the rawdata.
        """
    # Setting parameters value from 'set_rawdata_params'
    years_list, print_params = set_rawdata_params[0:2]

    print_step_title(f"TRY SETTING RAWDATA FOR {years_list}", print_params)

    rawdata_status = True
    missing_rawdata_dic = {}
    bck_status = False
    bck_rawdata_dic = {}
    for database in bm_pg.BDD_LIST:
        empty_file_datatype = bm_pg.EMPTY_FILE_DATATYPE_DIC[database]
        rawdata_return = _set_database_rawdata(database, empty_file_datatype, set_rawdata_params)
        extract_root_path, missing_rawdata, bck_rawdata = rawdata_return
        if missing_rawdata:
            missing_rawdata_dic[database] = [extract_root_path, missing_rawdata]
            rawdata_status = False
        if bck_rawdata:
            bck_rawdata_dic[database] = [extract_root_path, bck_rawdata]
            bck_status = True
    return bck_rawdata_dic, bck_status, missing_rawdata_dic, rawdata_status


def read_parsing_dict(parsing_path, parsing_filenames_dict, save_extent):
    """Reads the dataframes of the parsing results from files of a specified type.

    Args:
        parsing_path (path): Full path to the folder where the parsing \
        results are located.
        parsing_filenames_dict (dict): Dict keyed by the parsing items and valued \
        by the file names of the parsing results.
        save_extent (str): File type given by file extension without the dot separator \
        (ex: "xlsx" for Excel file type).
    Returns:
        (dict): Parsing results keyed by parsing items \
        given by 'PARSING_ITEMS_LIST' global imported from \
        the package imported as bp and valued by the dataframes \
        of parsing results.
    """
    parsing_dict = {}
    # Cycling on parsing items
    for item in bm_pg.PARSING_KEYS_DIC['parsing']:
        item_df = None
        if save_extent=="xlsx":
            item_xlsx_file = parsing_filenames_dict[item] + ".xlsx"
            item_xlsx_path = parsing_path / Path(item_xlsx_file)
            if item_xlsx_path.is_file():
                try:
                    item_df = pd.read_excel(item_xlsx_path)
                except pd.errors.EmptyDataError:
                    item_df = pd.DataFrame()
        elif save_extent=="dat":
            item_tsv_file = parsing_filenames_dict[item] + ".dat"
            item_tsv_path = parsing_path / Path(item_tsv_file)
            if item_tsv_path.is_file():
                try:
                    item_df = pd.read_csv(item_tsv_path, sep="\t")
                except pd.errors.EmptyDataError:
                    item_df = pd.DataFrame()

        if item_df is not None:
            parsing_dict[item] = item_df
    return parsing_dict


def _compute_col_pub_number(cols, in_left_authorsinst_df, in_left_pub_ids):
    """Computes the number of publications' IDs for which the value in the specified columns is 1.

    Args:
        cols: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        in_left_authorsinst_df: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        in_left_pub_ids: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (tup): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    # Setting parameters from globals
    pub_id_col = bm_pg.COL_NAMES['pub_id']

    # Selecting the publication IDs tagged in 'col' column
    sub_data_dict = {}
    for col in cols:
        sub_data_dict[col] = in_left_authorsinst_df[in_left_authorsinst_df[col]==1]
        sub_data_dict[col] = sub_data_dict[col].drop_duplicates(subset=[pub_id_col])
    sub_data_df = concat_dfs(list(sub_data_dict.values()))
    sub_data_df = sub_data_df.drop_duplicates(subset=[pub_id_col])

    # Computing the number of publications tagged in 'col' column
    col_pub_nb = len(sub_data_df)

    # Keeping only the data without tag in 'col' column
    pub_ids_to_drop = sub_data_df[pub_id_col].to_list()
    out_left_pub_ids = list(set(in_left_pub_ids)-set(pub_ids_to_drop))
    out_left_authorsinst_df = in_left_authorsinst_df[in_left_authorsinst_df[pub_id_col].isin(out_left_pub_ids)]

    return col_pub_nb, out_left_authorsinst_df, out_left_pub_ids


def compute_dedup_pub_number(org_dict, dedup_parsing_dict):
    """Computes publications numbers resulting from the deduplication of parsing results.

    The function builds a dictionary keyed by the tags of Institute's publications as given
    by the 'org_dict' arg and valued by corresponding computed number of publications. 
    The total number of publication is given at key "all".

    Args:
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
        dedup_parsing_dict (dict): Parsing results keyed by parsing items \
        given by 'PARSING_ITEMS_LIST' global imported from the package \
        imported as 'bp' and valued by the data (dataframes) of parsing results.
    Returns:
        (tup): (Total number of articles (int), Number of articles tagged \
        to be of the Institute).
    """
    # Setting parameters from globals
    pub_id_col = bm_pg.COL_NAMES['pub_id']

    # Setting useful Institute's parameters
    institute_cols_list = org_dict['affils_info']['institute_cols']
    orphan_drop_dict = dict(zip(institute_cols_list, org_dict['orphan_info']['affils_drop'].values()))
    institute_select_cols = [col for col in orphan_drop_dict if not orphan_drop_dict[col]]

    # Getting useful parsing results
    parsing_pub_df, authaddr_df = [dedup_parsing_dict[key]
                                   for key in bm_pg.PARSING_KEYS_DIC['dedup_pub_nb']]

    # Computing the total publications-number
    all_pub_nb = len(parsing_pub_df)
    all_pub_ids = parsing_pub_df[pub_id_col].to_list()

    # Computing the number of articles tagged as of the Institute
    return_tup = _compute_col_pub_number(institute_select_cols, authaddr_df, all_pub_ids)
    institute_pub_nb, _, _ = return_tup
    return all_pub_nb, institute_pub_nb


def build_and_save_dedup_db_ids(dedup_article_df, parsing_path_dict, dedup_db_infos):
    """Builds and save the list of the database identifiers kept after the deduplication process.

    It is based on the concatenation of the database identifiers through the `concat_dfs` function
    of the same module and the selection of the identifiers kept after the deduplication process.

    Args:
        dedup_article_df (dataframe): The articles data resulting from the deduplication process.
        parsing_path_dict (dict): The full path to the data resulting from all parsing steps.
        dedup_db_infos (list): Parameters for  final saving of deduplication results composed \
        of the Full path to working folder (path), of the data combination type from \
        corpuses databases (str), and of the 4 digits year of the corpus (str).
    Returns:
        (dict): Keyed by database types and valued by number of kept publications for each database type.
    """
    # Setting parameters from globals
    pub_id_col = bm_pg.COL_NAMES['pub_id']
    dbs_ids_col = bm_pg.DB_ID_COLS["all_dbs"]
    source_col = bm_pg.COL_NAMES_ADD['source']

    # Building the list of identifiers data of each database type
    db_ids_dfs_list = []
    increment = 0
    for db_type in bm_pg.BDD_LIST:
        # Getting the identifiers list for the selected database-type
        db_ids_file = f"{db_type.capitalize()}{bm_pg.IDS_FILE_BASE}"
        db_ids_path = parsing_path_dict[db_type] / Path(db_ids_file)
        db_ids_df = pd.read_excel(db_ids_path)

        if not db_ids_df.empty:
            # Incrementing the Pub_id for the concatenation to align with the deduplication data
            db_ids_df[pub_id_col] = db_ids_df[pub_id_col].apply(lambda x: x + increment)

            # Enhancing the data with the database-type name set in a new column
            db_ids_df[source_col] = db_type

            # Setting the same column name for the database identifiers to allow data concatenation
            db_ids_df = db_ids_df.rename({bm_pg.DB_ID_COLS[db_type]: dbs_ids_col}, axis=1)
            db_ids_dfs_list.append(db_ids_df)
        increment += len(db_ids_df) # indent changed after pylint scan

    # Building the full identifiers data by concatenating the ones of each database type
    all_db_ids_df = concat_dfs(db_ids_dfs_list, dedup=False)

    # Selecting the identifiers data kept after the deduplication process
    pub_ids_list = dedup_article_df[pub_id_col].to_list()
    dedup_db_ids_df = all_db_ids_df[all_db_ids_df[pub_id_col].isin(pub_ids_list)]

    # Saving the resulting identifiers data
    save_db_ids_data(dedup_db_ids_df, parsing_path_dict["dedup"], "dedup", dedup_infos=dedup_db_infos)

    # Computing the number of kept identifiers per database type
    ids_nb_dict = {}
    for db_type in bm_pg.BDD_LIST:
        db_df = dedup_db_ids_df[dedup_db_ids_df[source_col]==db_type]
        ids_nb_dict[db_type] = len(db_df)
    return ids_nb_dict


def convert_parsing_keys_to_bm(bp_parsing_dict):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        bp_parsing_dict: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (dict): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    parsing_dict = {key: bp_parsing_dict[bm_pg.PARSING_KEYS_CONVERT_DIC[key]]
                    for key in bm_pg.PARSING_KEYS_DIC['all']
                    if bm_pg.PARSING_KEYS_CONVERT_DIC[key] in bp_parsing_dict.keys()}
    return parsing_dict


def revers_parsing_keys_to_bp(parsing_dict):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        parsing_dict: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (dict): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    bp_parsing_dict = {key: parsing_dict[bm_pg.PARSING_KEYS_REVERT_DIC[key]]
                       for key in bm_pg.PARSING_ITEMS_LIST
                       if bm_pg.PARSING_KEYS_REVERT_DIC[key] in parsing_dict.keys()}
    return bp_parsing_dict


def _set_scopus_cat_info(wf_path):
    """Builds the path to database extractions and the file 
    names ending that are specific to the data type 'datatype'.

    It also sets the folder name of the empty files required for 
    specific data types (ex: using only "WoS" datatype requires 
    empty files for Scopus extractions). 
    To do that, it uses the global 'ARCHI_EXTRACT' defined 
    in the module imported as bm_pg.

    Args:
        wf_path (path): The path to the working folder.
    Returns:
        (tup): (path to database extractions (path), \
        file name ending (str), \
        path to the folder of empty files (path)).
    """
    # Setting useful aliases
    extraction_folder = bm_pg.ARCHI_EXTRACT["root"]
    database_folder = bm_pg.ARCHI_EXTRACT[bm_pg.SCOPUS]["root"]

    # Setting useful paths
    extraction_folder_path = wf_path / Path(extraction_folder)
    database_folder_path = extraction_folder_path / Path(database_folder)
    scopus_cat_folder_path = database_folder_path / Path(bm_pg.ARCHI_EXTRACT["categories"])
    scopus_cat_codes_path = scopus_cat_folder_path / Path(bm_pg.SCOPUS_CAT_CODES)
    scopus_journals_issn_cat_path = scopus_cat_folder_path / Path(bm_pg.SCOPUS_JOURNALS_ISSN_CAT)

    return scopus_cat_codes_path, scopus_journals_issn_cat_path


def rawdata_parsing(rawparse_params, rawdata_path, parsing_path,
                    database, progress_callback=None):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        rawparse_params: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        rawdata_path: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        parsing_path: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        database: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        progress_callback: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (tup): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """

    # Setting parameters values from params_list
    (corpus_year, print_params, datatype, wf_path,
     parse_affil_params_dic, parsing_filenames_dict) = rawparse_params

    print_step_title(f"PARSING OF {database.upper()} DATA FOR {corpus_year}",
                     print_params)

    print_step_text("\nParsing...", print_params)
    scopus_cat_paths = _set_scopus_cat_info(wf_path)
    parsing_tup = bp_biblio_parser(rawdata_path, database, affil_filter_list=None,
                                   affil_params_dic=parse_affil_params_dic,
                                   scopus_cat_paths=scopus_cat_paths)
    bp_parsing_dict, fails_dict, db_ids_df = parsing_tup[0], parsing_tup[1], parsing_tup[2]
    parsing_dict = convert_parsing_keys_to_bm(bp_parsing_dict)
    if len(parsing_tup)>3:
        correction_dict = dict(zip(list(bm_pg.RAWDATA_CORRECT.keys()), parsing_tup[3:]))
        save_rawdata_correction(correction_dict, rawdata_path, database)
        print_step_text(f"{bm_pg.TAB}- Data of correction in rawdata of authors and addresses saved for control",
                        print_params)
    pubs_nb = 0
    if fails_dict:
        pubs_nb = fails_dict["number of article"]
    if progress_callback:
        progress_callback(80)

    save_parsing_dict(parsing_dict, parsing_path, parsing_filenames_dict, bm_pg.TSV_SAVE_EXTENT)
    if progress_callback:
        progress_callback(90)

    save_fails_dict(fails_dict, parsing_path)
    save_db_ids_data(db_ids_df, parsing_path, database)
    print_step_text(f"{bm_pg.TAB}- Parsing results built and saved for {pubs_nb} publications",
                    print_params)
    if progress_callback:
        progress_callback(95)

    # Building the data for addresses correction by the user
    unknown_countries_empty, all_countries_corrected, correct_files_list = True, True, []
    if database.lower() in datatype.lower():
        correct_params = [database, corpus_year, print_params]
        return_tup = build_and_save_unknown_country_data(parsing_dict, parsing_path,
                                                         bm_pg.UNKNOWN_COUNTRY, correct_params)
        unknown_countries_empty, all_countries_corrected, correct_files_list = return_tup
    raw_parse_tup = (pubs_nb, unknown_countries_empty, all_countries_corrected, correct_files_list)
    return raw_parse_tup


def _set_db_parsing_data(db, datatype, db_parse_path, parse_base_params_list):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        db: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        datatype: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        db_parse_path: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        parse_base_params_list: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (tup): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    parsing_filenames_dict = parse_base_params_list[3]

    db_single_status = False
    db_parsing_dict = {}
    other_dbs_list = list(set(bm_pg.BDD_LIST) - {db})

    if db.lower() in datatype.lower():
        # Setting the 'db' database parsing results before correction
        db_parsing_dict = read_parsing_dict(db_parse_path, parsing_filenames_dict,
                                             bm_pg.TSV_SAVE_EXTENT)
        # Correcting the 'db' database parsing results
        db_params_list = [db] + parse_base_params_list
        correct_status = correct_parsing(db_params_list, db_parse_path,
                                         db_parsing_dict, bm_pg.UNKNOWN_COUNTRY)
        if correct_status:
            db_parsing_dict = read_parsing_dict(db_parse_path, parsing_filenames_dict,
                                                bm_pg.TSV_SAVE_EXTENT)

        if not any(db.lower() in datatype.lower() for db in other_dbs_list):
            # Managing the case of a single database by Linking other parsings
            # to Scopus parsings what would be the changes in the Scopus parsings
            db_single_status = True
    return db_parsing_dict, db_single_status


def _set_parsings_to_concat(datatype, parsing_path_dict, parse_base_params_list):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        datatype: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        parsing_path_dict: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        parse_base_params_list: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (tup): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    # Setting and correcting the parsing results to concatenate
    dbs_parsings_dict = {}
    single_db = ""
    for db in bm_pg.BDD_LIST:
        return_tup = _set_db_parsing_data(db, datatype, parsing_path_dict[db],
                                          parse_base_params_list)
        db_parsing_dict, db_single_status = return_tup
        if db_single_status:
            single_db = db
        dbs_parsings_dict[db] = db_parsing_dict
    return dbs_parsings_dict, single_db


def _dedup_concat_single_parsing(bp_concat_parsing_dict, concat_parsing_dict):
    """Deduplicates concatenated parsings results for the case of single database parsing use.

    Args:
        bp_concat_parsing_dict (dict): Parsing data with original keys of BiblioParsing package.
        concat_parsing_dict (dict): Parsing data with keys of BiblioMeter package.
    Returns:
        (tup): Composed of the deduplicated parsing data (dict) keyed \
        with the dedicated keys of the two packages. 
    """
    pub_id_col = bm_pg.COL_NAMES['pub_id']
    pub_parsing_item = bm_pg.PARSING_KEYS_DIC['parsing_pub']
    pub_df = concat_parsing_dict[pub_parsing_item]
    dropping_cols = list(set(pub_df.keys()) - {pub_id_col})
    pub_df = pub_df.drop_duplicates(subset=dropping_cols)
    pub_ids_to_keep = list(set(pub_df[pub_id_col]))
    for key, key_df in bp_concat_parsing_dict.items():
        bp_concat_parsing_dict[key] = key_df[key_df[pub_id_col].isin(pub_ids_to_keep)]
    concat_parsing_dict = convert_parsing_keys_to_bm(bp_concat_parsing_dict)
    return bp_concat_parsing_dict, concat_parsing_dict


def deduplicate_parsing(dedup_params_list, progress_callback=None):
    """ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Args:
        dedup_params_list: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
        progress_callback: !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.

    Returns:
        (tup): !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!.
    """
    (corpus_year, print_params, institute, org_dict, wf_path, datatype, parse_affil_params_dic,
     dedup_affil_params_dic, parsing_filenames_dict) = dedup_params_list
    parse_base_params_list = [corpus_year, print_params, parse_affil_params_dic, parsing_filenames_dict]
    affils_filter = org_dict['affils_info']['affils_filter']

    print_step_title(f"DEDUPLICATION OF PARSINGS FOR {corpus_year}", print_params)

    # Getting the full paths of the working folder architecture for the corpus "corpus_year"
    _, parsing_path_dict = set_rawdata_and_parsing_paths(wf_path, corpus_year, bm_pg.BDD_LIST)

    # Setting useful paths for corpus deduplication
    concat_path, dedup_path = parsing_path_dict["concat"], parsing_path_dict["dedup"]

    # Setting and correcting the parsing results to concatenate
    dbs_parsings_dict, single_db = _set_parsings_to_concat(datatype, parsing_path_dict, parse_base_params_list)
    if progress_callback:
        progress_callback(15)

    print_step_text("\nConcatenating parsing data...", print_params)
    if single_db:
        bp_scopus_parsing_dict = revers_parsing_keys_to_bp(dbs_parsings_dict[single_db])
        bp_wos_parsing_dict = revers_parsing_keys_to_bp(dbs_parsings_dict[single_db])
    else:
        bp_scopus_parsing_dict = revers_parsing_keys_to_bp(dbs_parsings_dict[bm_pg.SCOPUS])
        bp_wos_parsing_dict = revers_parsing_keys_to_bp(dbs_parsings_dict[bm_pg.WOS])

    if bm_pg.FIRST_BDD==bm_pg.SCOPUS:
        bp_concat_parsing_dict = bp_concatenate_parsing(bp_scopus_parsing_dict, bp_wos_parsing_dict,
                                                        affil_filter_list=affils_filter)
    else:
        bp_concat_parsing_dict = bp_concatenate_parsing(bp_wos_parsing_dict, bp_scopus_parsing_dict,
                                                        affil_filter_list=affils_filter)
    concat_parsing_dict = convert_parsing_keys_to_bm(bp_concat_parsing_dict)
    if single_db:
        bp_concat_parsing_dict, concat_parsing_dict = _dedup_concat_single_parsing(bp_concat_parsing_dict,
                                                                                   concat_parsing_dict)
        print_step_text(f"{bm_pg.TAB}- Single parsing data concatenated and deduplicated", print_params)
    if progress_callback:
        progress_callback(25)

    save_parsing_dict(concat_parsing_dict, concat_path,
                      parsing_filenames_dict, bm_pg.TSV_SAVE_EXTENT)
    print_step_text(f"{bm_pg.TAB}- Parsing data concatenated and saved", print_params)
    if progress_callback:
        progress_callback(30)

    print_step_text("\nDeduplicating parsing data...", print_params)
    bp_dedup_parsing_dict = bp_deduplicate_parsing(bp_concat_parsing_dict, norm_affil_status=False,
                                                   affil_params_dic=dedup_affil_params_dic)

    dedup_parsing_dict = convert_parsing_keys_to_bm(bp_dedup_parsing_dict)
    dedup_pub_nb, dedup_institute_pub_nb = compute_dedup_pub_number(org_dict, dedup_parsing_dict)
    _dedup_infos= [wf_path, datatype, corpus_year]
    pubs_df = dedup_parsing_dict['pub']
    ids_nb_dict = build_and_save_dedup_db_ids(pubs_df, parsing_path_dict, _dedup_infos)
    if progress_callback:
        progress_callback(90)

    save_parsing_dict(dedup_parsing_dict, dedup_path, parsing_filenames_dict, bm_pg.TSV_SAVE_EXTENT,
                      dedup_infos=_dedup_infos)

    # Setting text to print at step end
    step_txt = f"{bm_pg.TAB}- All parsing results saved as final results for {dedup_pub_nb} publications"
    for db_type, db_nb in ids_nb_dict.items():
        step_txt += f"\n{bm_pg.TAB}- The number of kept publications for {db_type} is {db_nb}"
    step_txt += f"\n{bm_pg.TAB}- Only {dedup_institute_pub_nb} include an author affiliated to the {institute}"
    print_step_text(step_txt, print_params)
    return dedup_pub_nb, dedup_institute_pub_nb, ids_nb_dict
