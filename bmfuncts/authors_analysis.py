"""Module of functions for authors-list analysis
in terms of author position in authors list and number of publications per authors.

"""
__all__ = ['authors_analysis',
          ]


# Standard library imports
import os
from pathlib import Path

# 3rd party imports
import pandas as pd

# Local imports
import bmfuncts.pub_globals as bm_pg
from bmfuncts.format_files import format_page
from bmfuncts.read_final_results import keep_only_final_pub_data
from bmfuncts.read_final_results import read_final_dedup
from bmfuncts.read_final_results import read_final_set_homonyms_data
from bmfuncts.rename_cols import set_homonym_col_names
from bmfuncts.save_final_results import save_final_results
from bmfuncts.save_final_results import set_results_folder_path
from bmfuncts.useful_functs import concat_dfs
from bmfuncts.useful_functs import name_capwords
from bmfuncts.useful_functs import print_step_text
from bmfuncts.useful_functs import print_temp_text
from bmfuncts.useful_functs import set_year_pub_id


def _read_authors_data(dedup_read_params):
    """Reads saved authors' data resulting from the parsing step.

    It uses the `read_final_dedup` function of 
    the `bmfuncts.read_final_results` module.

    Args:
        dedup_read_params (list): Composed of the 4 digits year of the corpus, \
        of the full path to working folder, of the dict giving the name of \
        the parsing file for each parsed item and of the full path to the folder \
        where final results are saved.
    Returns:
        (dataframe): The dataframe of the authors' data.
    """
    # Getting the dict of deduplication results
    dedup_parsing_dict = read_final_dedup(dedup_read_params)

    # Getting ID of each author with author name per publication
    au_key = bm_pg.PARSING_KEYS_DIC['au_analysis'][0]
    authors_df = dedup_parsing_dict[au_key]
    return authors_df


def _set_au_analysis_cols(institute, org_dict):
    """Builds a dict setting selected columns names for the process 
    of building authors analysis data.

    This is done through the `set_homonym_col_names` function imported from the 
    `bmfuncts.rename_cols` module.

    Args:
        institute (str): Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (dict): The built dict.
    """
    # Setting useful column names from homonyms file
    homonyms_col_dic = set_homonym_col_names(institute, org_dict)

    au_analysis_cols_dic = {'pub_id_col'            : homonyms_col_dic['pub_id'],
                            'au_id_col'             : homonyms_col_dic['author_id'],
                            'institute_au_col'      : homonyms_col_dic['inst_author'],
                            'first_au_col'          : homonyms_col_dic['first_author'],
                            'mat_col'               : homonyms_col_dic['matricul'],
                            'type_col'              : homonyms_col_dic['author_type'],
                            'empl_col'              : homonyms_col_dic['empl_full_name'],
                            'doctype_col'           : homonyms_col_dic['doc_type'],
                            'nb_au_col'             : bm_pg.COL_NAMES_AUTHOR_ANALYSIS['author_nb'],
                            'is_first_col'          : bm_pg.COL_NAMES_AUTHOR_ANALYSIS['is_first_author'],
                            'is_last_col'           : bm_pg.COL_NAMES_AUTHOR_ANALYSIS['is_last_author'],
                            'nb_pub_col'            : bm_pg.COL_NAMES_AUTHOR_ANALYSIS['pub_nb'],
                            'pub_list_col'          : bm_pg.COL_NAMES_ADD['pub_ids list'],
                            'final_institute_au_col': bm_pg.COL_NAMES_ADD['name_as_auth'],
                            'final_empl_col'        : bm_pg.COL_NAMES_ADD['name_as_empl'],
                           }

    return au_analysis_cols_dic


def _build_auth_nb_per_pub(au_stat_params_list, cols_list):
    """Builds the data of authors number per publications.

    It uses the `_read_authors_data` internal function to get 
    the authors data resulting from the parsing step.

    Args:
        au_stat_params_list (list): Composed of the 4 digits year of the corpus, \
        of the dict giving the name of the parsing file for each parsed item \
        and of the full path to the folder where final results are saved.
        cols_list (list):  Composed of Pub-ID column name (str) and \
        of authors-number column name (str).
    Returns:
        (dataframe): The dataframe of the authors number per publications.
    """
    # Setting parameters value from 'au_nb_params_list'
    corpus_year = au_stat_params_list[0]

    # Setting useful col list from args
    pub_id_col, nb_au_col = cols_list

    # Getting the authors per pub-ID file from parsing results
    authors_df = _read_authors_data(au_stat_params_list)

    # Creating a dataframe with a column with number of authors per pub-ID
    count_auth_df = pd.DataFrame()
    for _, pub_df in authors_df.groupby(pub_id_col):
        pub_count_auth_df = pub_df[pub_id_col].value_counts().to_frame()
        pub_count_auth_df = pub_count_auth_df.rename(columns={"count": nb_au_col})
        pub_count_auth_df = pub_count_auth_df.reset_index()
        count_auth_df = concat_dfs([count_auth_df, pub_count_auth_df])

    count_auth_df = set_year_pub_id(count_auth_df, corpus_year, pub_id_col)
    return count_auth_df


def _enhance_author_employee_data(kept_pub_authors_df, count_auth_df, au_analysis_cols_dic):
    # Setting useful columns names from 'au_analysis_cols_dic'
    col_keys = ['pub_id_col', 'au_id_col', 'institute_au_col', 'first_au_col', 'mat_col',
                'type_col', 'empl_col', 'nb_au_col', 'is_first_col', 'is_last_col']
    au_empl_cols = [au_analysis_cols_dic[key] for key in col_keys]
    (pub_id_col, au_id_col, institute_au_col, first_au_col, mat_col, type_col, empl_col,
     nb_au_col, is_first_col, is_last_col) = au_empl_cols

    # Initializing dataframe to build
    homonyms_select_cols = au_empl_cols[0:7]
    author_employee_df = pd.DataFrame(columns=au_empl_cols)
    for col in homonyms_select_cols:
        author_employee_df[col] = kept_pub_authors_df[col].copy()

    # Setting the values in the new columns
    author_employee_df[nb_au_col] = 0
    author_employee_df[is_first_col] = 0
    author_employee_df[is_last_col] = 0
    for idx, row in author_employee_df.iterrows():
        # Setting useful values
        pub_id = row[pub_id_col]
        author_pos = int(row[au_id_col]) + 1
        authors_nb = int(count_auth_df[count_auth_df[pub_id_col]==pub_id][nb_au_col][0])

        # Completing row
        author_employee_df.loc[idx, nb_au_col] = authors_nb
        if author_pos==1:
            author_employee_df.loc[idx, is_first_col] = 1
        if author_pos==authors_nb:
            author_employee_df.loc[idx, is_last_col] = 1

    author_employee_df = author_employee_df.sort_values(by=[pub_id_col, au_id_col], axis=0)
    cols_order = [pub_id_col, nb_au_col, au_id_col, institute_au_col, first_au_col,
                  empl_col, mat_col, type_col, is_first_col, is_last_col]
    author_employee_df = author_employee_df[cols_order]

    # Capitalize names
    author_employee_df[institute_au_col] = author_employee_df[institute_au_col].apply(name_capwords)
    author_employee_df[empl_col] = author_employee_df[empl_col].apply(name_capwords)
    return author_employee_df


def _build_author_employee_data(auth_params_list, au_analysis_cols_dic):
    """Builds data of authors per publication with corresponding employee name, 
    number of authors, author position in the authors list.

    Specifically, it uses the `_build_auth_nb_per_pub` and `_enhance_author_employee_data` 
    internal functions. 
    The input data are as follows:
    - The publications list with one row per Institute's author and its attributes 
    got through the `read_final_set_homonyms_data` internal function; this list 
    has been initially built through the `set_saved_homonyms` 
    function of the `bmfuncts.use_homonyms` module.
    - The number of authors per pub-ID got from the saved parsing results through 
    the `_build_auth_nb_per_pub` internal function.

    Args:
        auth_params_list (list): Composed of the 4 digits year of the corpus, \
        of the print parameters, of the full path to working folder, \
        of the data-combination type (str) from corpuses databases and \
        of the dict giving the name of the parsing file for each parsed item.
        au_analysis_cols_dic (dict): The dict giving the columns names for the \
        process of building authors analysis data.
    Returns:
        (dataframe): The authors' data per publications.
    """
    # Setting parameters value from 'auth_params_list'
    corpus_year, print_params, wf_path, datatype, parsing_filenames_dict = auth_params_list
    print_step_text("\nBuilding enhanced data of Institute's authors per publication...", print_params)

    # Setting input-data path
    final_results_path = set_results_folder_path(wf_path, datatype)

    # Setting useful columns names from 'au_analysis_cols_dic'
    col_keys = ['pub_id_col', 'nb_au_col', 'doctype_col']
    pub_id_col, nb_au_col, doctype_col = [au_analysis_cols_dic[key] for key in col_keys]

    # Getting the publications list with one row per Institute's author
    # and its attributes columns
    txt_len = print_temp_text(f"{bm_pg.TAB}- Getting the final results of homonyms resolution...",
                              txt_end=True)
    all_pub_authors_df = read_final_set_homonyms_data(final_results_path, corpus_year)
    print_step_text(f"{bm_pg.TAB}- Employees data of Institute's authors set from homonyms-resolution results",
                    print_params, prev_txt_len=txt_len)

    # Computing the number of authors per pub-ID from parsing results
    txt_len = print_temp_text(f"{bm_pg.TAB}- Computing the number of authors per publication from parsing results...",
                              txt_end=True)
    count_select_cols = [pub_id_col, nb_au_col]
    au_nb_params_list = [corpus_year, parsing_filenames_dict, final_results_path]
    count_auth_df = _build_auth_nb_per_pub(au_nb_params_list, count_select_cols)
    print_step_text(f"{bm_pg.TAB}- Data of number of authors per publication built from parsing results",
                    print_params, prev_txt_len=txt_len)

    # Selecting only data related to the consolidated publications list
    cols_list = [pub_id_col, doctype_col]
    kept_pub_authors_df = keep_only_final_pub_data(all_pub_authors_df, final_results_path,
                                                   corpus_year, cols_list)

    # Enhancing the kept data with complementary information
    txt_len = print_temp_text(f"{bm_pg.TAB}- Enhancing data of Institute's authors per publication...",
                              txt_end=True)
    author_employee_df = _enhance_author_employee_data(kept_pub_authors_df, count_auth_df, au_analysis_cols_dic)
    print_step_text(f"{bm_pg.TAB}- Institute's authors data per publication enhanced",
                    print_params, prev_txt_len=txt_len)
    return author_employee_df


def _set_empl_pub_nb_data(au_empl_df, au_pub_cols):
    """Enhances the publications data of the author-employee with its number of publications, 
    the corresponding list of publications' IDs and the list of its names as author 
    in these publications.

    Args:
        au_empl_df (dataframe): The data to enhance.
        au_pub_cols (list): The useful col names.
    Returns:
        (dataframe): The enhanced data.
    """
    # Setting useful column names from 'au_pub_cols'
    (pub_id_col, institute_au_col, nb_pub_col,
     pub_list_col) = [au_pub_cols[idx] for idx in [0,4,5,6]]

    # Enhancing the publications data of the employee
    pub_id_list = list(au_empl_df[pub_id_col])
    author_names_list = list(set(au_empl_df[institute_au_col]))
    author_names = author_names_list[0]
    if len(author_names_list)>1:
        author_names = "; ".join(author_names_list)
    au_empl_df[institute_au_col] = author_names
    au_empl_df[nb_pub_col] = len(pub_id_list)
    au_empl_df[pub_list_col] = "; ".join(pub_id_list)
    au_empl_df = au_empl_df[au_pub_cols[1:]]
    au_empl_df.drop_duplicates()
    return au_empl_df


def _build_pub_nb_per_author_data(author_employee_df, au_analysis_cols_dic, print_params):
    """Builds the data of publications number per author of the Institute.

    Args:
        author_employee_df (dataframe): The dataframe of the authors \
        data per publications.
        au_analysis_cols_dic (dict): The dict giving the columns names for the \
        process of building authors analysis data.
    Returns:
        (dataframe): The data of publications number per author.
    """
    print_step_text("\nBuilding statistics data per Institute's author...", print_params)
    # Setting useful columns names from 'au_analysis_cols_dic'
    au_empl_col_keys = ['pub_id_col', 'mat_col', 'type_col', 'empl_col', 'institute_au_col']
    au_empl_select_cols = [au_analysis_cols_dic[key] for key in au_empl_col_keys]
    nb_pub_cols = [au_analysis_cols_dic[key] for key in ['nb_pub_col', 'pub_list_col']]
    au_pub_cols = au_empl_select_cols + nb_pub_cols
    empl_col, institute_au_col = au_empl_select_cols[3], au_empl_select_cols[4]

    # Selecting useful columns in author_employee_df
    sub_author_employee_df = author_employee_df[au_empl_select_cols].copy()

    # Building the targeted dataframe
    pub_nb_per_auth_df = pd.DataFrame()
    for _, au_empl_df in sub_author_employee_df.groupby(empl_col):
        au_empl_df = _set_empl_pub_nb_data(au_empl_df, au_pub_cols)
        pub_nb_per_auth_df = concat_dfs([pub_nb_per_auth_df, au_empl_df])
    pub_nb_per_auth_df = pub_nb_per_auth_df.drop_duplicates()

    # Renaming cols
    rename_dic = {empl_col        : au_analysis_cols_dic['final_empl_col'],
                  institute_au_col: au_analysis_cols_dic['final_institute_au_col']}
    author_employee_df = author_employee_df.rename(columns=rename_dic)
    pub_nb_per_auth_df = pub_nb_per_auth_df.rename(columns=rename_dic)
    print_step_text(f"{bm_pg.TAB}- Data of publications number per Institute's author built",
                    print_params)

    return author_employee_df, pub_nb_per_auth_df


def _set_au_files_params(wf_path, corpus_year):
    """Sets authors analysis specific files and folder paths.

    Args:
        wf_path (path): Full path to working folder.
        corpus_year (str): 4 digits year of the corpus.
    Returns:
        (tup): publications-lists folder name, \
        base for building names of publications-list files, \
        base for building names of missing-IFs files, \
        name for building names of missing-ISSNs files.
    """
    # Setting useful aliases
    analysis_folder_alias = bm_pg.ARCHI_YEAR["analyses"]
    au_analysis_folder_alias = bm_pg.ARCHI_YEAR["authors analysis"]
    au_file_alias = bm_pg.ARCHI_YEAR["authors file name"]
    au_stat_file_alias = bm_pg.ARCHI_YEAR["authors weight file name"]

    # Setting useful files names
    year_au_file = au_file_alias + " " + corpus_year + ".xlsx"
    year_au_stat_file = au_stat_file_alias + " " + corpus_year + ".xlsx"

    # Setting useful paths
    year_folder_path = wf_path / Path(corpus_year)
    analysis_folder_path = year_folder_path / Path(analysis_folder_alias)
    au_analysis_folder_path = analysis_folder_path / Path(au_analysis_folder_alias)
    au_empl_xlsx_file_path = Path(au_analysis_folder_path) / Path(year_au_file)
    au_stat_xlsx_file_path = Path(au_analysis_folder_path) / Path(year_au_stat_file)

    # Creating required output folders
    if not os.path.exists(analysis_folder_path):
        os.makedirs(analysis_folder_path)
    if not os.path.exists(au_analysis_folder_path):
        os.makedirs(au_analysis_folder_path)

    return au_analysis_folder_path, au_empl_xlsx_file_path, au_stat_xlsx_file_path


def _save_au_analysis_results(save_dfs, save_params, save_paths, progress_callback,
                              progress_status):
    # Setting parameters' values from args
    author_employee_df, pub_nb_per_author_df = save_dfs
    corpus_year, print_params, institute, org_dict, wf_path, datatype = save_params
    au_empl_xlsx_file_path, au_stat_xlsx_file_path = save_paths

    txt_len = print_temp_text(f"{bm_pg.TAB}-Saving author's scientific production data...",
                              txt_end=True)

    # Saving the author-employee dataframe as formatted EXCEL file
    auth_df_title = 'authors'
    wb, ws = format_page(author_employee_df, auth_df_title)
    ws.title = 'Auteurs ' + corpus_year
    wb.save(au_empl_xlsx_file_path)
    if progress_callback:
        progress_callback(progress_status + 10)

    # Saving the author-statistics dataframe as formatted EXCEL file
    auth_stat_df_title = 'authors_stat'
    wb, ws = format_page(pub_nb_per_author_df, auth_stat_df_title)
    ws.title = 'Stat auteurs ' + corpus_year
    wb.save(au_stat_xlsx_file_path)
    if progress_callback:
        progress_callback(progress_status + 20)

    # Saving authors analysis as final result
    status_values = len(bm_pg.RESULTS_TO_SAVE) * [False]
    results_to_save_dict = dict(zip(bm_pg.RESULTS_TO_SAVE, status_values))
    results_to_save_dict["authors"] = True
    final_save_params = [corpus_year, institute, org_dict, wf_path, datatype]
    save_final_results(final_save_params, results_to_save_dict)
    if progress_callback:
        progress_callback(100)
    print_step_text(f"{bm_pg.TAB}- Data saved as formatted EXCEL file and as final results",
                    print_params, prev_txt_len=txt_len)


def authors_analysis(params_list, progress_callback=None):
    """Performs the analysis of authors data of the 'corpus_year' corpus.

    This is done through the following steps:

    1. Sets the column names  useful for building authors analysis data 
    through the `_set_useful_cols` internal function.
    2. Builds data of authors per publication with corresponding employee name, 
    number of authors, author position in the authors list through the 
    `_build_author_employee_data` internal function.
    3. Builds the data of publications number per author through the 
    `_build_pub_nb_per_author_data` internal function.
    4. Saves the results of this analysis as openpyxl workbooks through the \
    `format_page` function imported from `bmfuncts.format_files` module.
    5. Saves the results of this analysis for the 'datatype' case through the \
    `save_final_results` function imported from `bmfuncts.save_final_results` module.

    To Do: Updates database of key performance indicators (KPIs) of the Institute \
    with the results of this analysis through the `_update_kpi_database` internal function.

    Args:
        params_list (list): The list composed of the Institute's name (str), \
        of the organization structure (dict) of the Institute as set through \
        the `set_org_params` function of the `bmfuncts.config_utils` module, \
        of the full path to working folder (path), of the data combination type \
        of corpuses databases (str), of the printing parameters, of the 4 digits \
        year of the corpus and of the item key for selecting authors' parsing results.
        progress_callback (function): Function for updating ProgressBar \
        tkinter widget status (default = None).
    Returns:
        (path): Full path to the folder where results of authors analysis \
        are saved.
    Note:
        To Do: Updates database of key performance indicators (KPIs) of the Institute \
        with the results of this analysis through the `_update_kpi_database` internal function.
    """
    # Setting parameters values from 'params_list'
    (corpus_year, print_params, institute, org_dict, wf_path, datatype,
     parsing_filenames_dict) = params_list

    # Setting useful paths
    au_stat_paths = _set_au_files_params(wf_path, corpus_year)
    au_analysis_folder_path = au_stat_paths[0]
    if progress_callback:
        progress_callback(10)

    # Setting dict giving column names
    au_analysis_cols_dic = _set_au_analysis_cols(institute, org_dict)

    # Building author_employee_df
    auth_params_list = [corpus_year, print_params, wf_path, datatype, parsing_filenames_dict]
    author_employee_df = _build_author_employee_data(auth_params_list, au_analysis_cols_dic)
    if progress_callback:
        progress_callback(50)

    # Building pub_nb_per_author_df
    return_tup = _build_pub_nb_per_author_data(author_employee_df, au_analysis_cols_dic, print_params)
    author_employee_df, pub_nb_per_author_df = return_tup
    progress_status = None
    if progress_callback:
        progress_status = 60
        progress_callback(progress_status)

    # Saving author's scientific production data
    save_dfs = [author_employee_df, pub_nb_per_author_df]
    save_params = params_list[0:6]
    save_paths = au_stat_paths[1:3]
    _save_au_analysis_results(save_dfs, save_params, save_paths, progress_callback, progress_status)

    return au_analysis_folder_path
