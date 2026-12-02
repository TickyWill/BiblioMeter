"""Module of functions for publications-list analysis of the Institute 
in terms of authors' geographical location and of authors' affiliations.

The statistical analysis is performed through the functions of 
the `build_affiliations_stat` module.
"""

__all__ = ['coupling_analysis']

# Standard Library imports
import os
from pathlib import Path

# 3rd party imports
import pandas as pd
from bpfuncts import build_norm_and_raw_affils as bp_build_norm_and_raw_affils

# Local imports
import bmfuncts.pub_globals as bm_pg
from bmfuncts.build_geo_stat import build_and_save_geo_stat
from bmfuncts.build_affiliations_stat import build_and_save_affiliations_stat
from bmfuncts.build_pub_addresses import build_institute_addresses_data
from bmfuncts.correct_dedup import correct_dedup
from bmfuncts.format_files import save_formatted_df_to_xlsx
from bmfuncts.read_final_results import build_pub_ids_dict
from bmfuncts.read_final_results import read_final_dedup
from bmfuncts.rename_cols import set_final_col_names
from bmfuncts.save_final_results import save_final_results
from bmfuncts.save_final_results import set_results_folder_path
from bmfuncts.useful_functs import concat_dfs
from bmfuncts.useful_functs import copy_dg_col_to_df
from bmfuncts.useful_functs import print_step_text
from bmfuncts.useful_functs import remove_file


def _set_co_cols_dic(institute, org_dict):
    """Builds a dict setting selected columns names for the process 
    of coupling analysis.

    This is done through the `set_final_col_names` function imported 
    from the `bmfuncts.rename_cols` module.

    Args:
        institute (str): Institute name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (dict): The built dict.
    """
    final_col_dic, _ = set_final_col_names(institute, org_dict)

    co_cols_dic = {'hash_id_col'      : bm_pg.COL_HASH['hash_id'],
                   'pub_id_col'       : bm_pg.COL_NAMES['pub_id'],
                   'doi_col'          : bm_pg.COL_NAMES['articles'][6],
                   'address_col'      : bm_pg.COL_NAMES['address'][2],
                   'address_id_col'   : bm_pg.COL_NAMES['institution'][1],
                   'affiliations_col' : bm_pg.COL_NAMES['institution'][2],
                   'countries_col'    : bm_pg.COL_NAMES['country'][2],
                   'raw_affil_col'    : "Raw affiliations",
                   'final_pub_id_col' : final_col_dic['pub_id'],
                   'final_doctype_col': final_col_dic['doc_type'],
                  }
    return co_cols_dic


def _set_co_files_params(wf_path, corpus_year, final_results_path):
    """Sets files, folders and full paths for the process of coupling analysis
    for a given corpus.

    The 'f_' prefix stands for the files, folders and paths values for saved final results.

    Args:
        wf_path (path): Full path to working folder.
        corpus_year (str): 4 digits year of the corpus.
    Returns:
        (tup): (the list of useful file names, \
        the list of useful folder names, the list of useful paths).
    """
    # Setting useful file names from globals
    addresses_to_correct_file_alias = bm_pg.ARCHI_RESULTS["false_addresses_file"]
    norm_affils_file_base_alias = bm_pg.ARCHI_YEAR["norm affils file name"]
    raw_affils_file_base_alias = bm_pg.ARCHI_YEAR["raw affils file name"]
    norm_affils_file = norm_affils_file_base_alias + '.xlsx'
    raw_affils_file = raw_affils_file_base_alias + '.xlsx'
    f_hash_id_file = f'{corpus_year} {bm_pg.ARCHI_YEAR["hash_id file name"]}'

    # Setting useful folder names from globals
    f_hash_id_folder_alias = bm_pg.ARCHI_RESULTS["hash_id"]
    analysis_folder_alias = bm_pg.ARCHI_YEAR["analyses"]
    affils_analysis_folder_alias = bm_pg.ARCHI_YEAR["affiliations analysis"]
    f_affils_analysis_folder_alias = bm_pg.ARCHI_RESULTS["affiliations"]

    # Setting useful paths for the data in the corpus' folder of the working folder
    year_folder_path = wf_path / Path(corpus_year)
    analysis_folder_path = year_folder_path / Path(analysis_folder_alias)
    affils_analysis_folder_path = analysis_folder_path / Path(affils_analysis_folder_alias)
    addresses_to_correct_path = affils_analysis_folder_path / Path(addresses_to_correct_file_alias)

    # Setting useful paths for the data in the corpus' folder of the final-results folder
    f_year_folder_path = final_results_path / Path(corpus_year)
    f_hash_ids_path = f_year_folder_path / Path(f_hash_id_folder_alias) / Path(f_hash_id_file)
    f_affils_analysis_folder_path = f_year_folder_path / Path(f_affils_analysis_folder_alias)
    f_norm_affil_file_path = f_affils_analysis_folder_path / Path(norm_affils_file)
    f_raw_affil_file_path = f_affils_analysis_folder_path / Path(raw_affils_file)

    # Creating required output folders
    if not os.path.exists(analysis_folder_path):
        os.makedirs(analysis_folder_path)
    if not os.path.exists(affils_analysis_folder_path):
        os.makedirs(affils_analysis_folder_path)
    if not os.path.exists(f_affils_analysis_folder_path):
        os.makedirs(f_affils_analysis_folder_path)

    files_list = [norm_affils_file, raw_affils_file]
    folders_list = [analysis_folder_alias, affils_analysis_folder_alias]
    paths_list = [analysis_folder_path, affils_analysis_folder_path, addresses_to_correct_path,
                  f_hash_ids_path, f_norm_affil_file_path, f_raw_affil_file_path]
    return files_list, folders_list, paths_list


def _built_co_pub_identifiers_data(ids_params, f_hash_ids_path, identifiers_cols):
    """Builds data of publications identifiers specific to a given deduplicated corpus parsing.

    Args:
        ids_params (list): Composed of the 4 digits year of the corpus, \
        of the dict giving the name of the parsing file for each parsed item \
        and of the full path to the folder where final results are saved.
        f_hash_ids_path (path): The full path to the hash-IDs file as final result.
        identifiers_cols (list): The column names of the publications identifiers.
    Returns:
        (list): The list composed of the data (dict) of database ID per publication ID \
        and the data (dict) of the DOI per publication ID.
    """
    # Setting parameters values from args
    hash_id_col, pub_id_col, doi_col = identifiers_cols

    # Building the data of hash-ID per publication-ID
    hash_ids_df = pd.read_excel(f_hash_ids_path)
    hash_ids_dict = dict(zip(hash_ids_df[pub_id_col], hash_ids_df[hash_id_col]))

    # Building the data of DOI per publication-ID
    dedup_read_params = ids_params
    dedup_parsing_dict = read_final_dedup(dedup_read_params)
    pub_parsing_key = bm_pg.PARSING_KEYS_DIC['parsing_pub']
    parsing_pub_df = dedup_parsing_dict[pub_parsing_key]
    dois_dict = dict(zip(parsing_pub_df[pub_id_col], parsing_pub_df[doi_col]))
    ids_dicts_list = [hash_ids_dict, dois_dict]
    return ids_dicts_list


def _standardize_affil_items(affils_list):
    std_affils_list = [affiliation.translate(bm_pg.SYMB_CHANGE).lower().strip()
                       for affiliation in affils_list]
    return std_affils_list


def _clean_unkept_affil(raw_affiliations_df, country_unkept_affil_file_path, cols_list):
    """Removes the affiliation items given in the file pointed by 'country_unkept_affil_file_path' 
    path from the raw-affiliations data.

    Args:
        raw_affiliations_df (dataframe): The initial data of raw affiliations.
        country_unkept_affil_file_path (path): The full path to the data of raw \
        affiliations that should be dropped from the initial data of raw affiliations.
        cols_list (list): The names of useful columns.
    Returns:
        (dataframe): The cleaned data of raw affiliations.
    """
    # Setting columns' names from 'cols_list' arg
    countries_col, raw_affil_col, affiliation_col = cols_list

    # Getting the affiliation items to remove as a dict keyed by country
    unkept_affil_items_dict = pd.read_excel(country_unkept_affil_file_path, sheet_name=None)
    unkept_countries_list = list(unkept_affil_items_dict.keys())

    new_raw_affiliations_df = pd.DataFrame()
    # Cycling on countries of the raw-affiliations data
    for country, country_raw_affil_df in raw_affiliations_df.groupby(countries_col):
        # Check if country is concerned by affiliation items removal
        if country in unkept_countries_list:
            # Setting the list of affiliation items to remove for the country and standardizing them
            unkept_affil_items_list = unkept_affil_items_dict[country][raw_affil_col].to_list()
            std_unkept_affil_items_list = _standardize_affil_items(unkept_affil_items_list)

            # Cycling on rows of the raw-affiliations data of the country
            for idx_row, raw_affil_row in country_raw_affil_df.iterrows():
                # Setting the list of the raw-affiliation items of the data row and standardizing them
                raw_affil_items_list = raw_affil_row[affiliation_col].split(";")
                std_raw_affil_items_list = _standardize_affil_items(raw_affil_items_list)

                # Cycling on the affiliation items to remove for the country
                # to drop them from the list of the raw-affiliation items if present
                for unkept_affil in std_unkept_affil_items_list:
                    if unkept_affil in std_raw_affil_items_list:
                        # Getting the index of the affiliation item to remove in the list of raw-affiliation items
                        affil_idx = std_raw_affil_items_list.index(unkept_affil)

                        # Droping by index the affiliation item to remove in the lists of raw-affiliation items
                        del std_raw_affil_items_list[affil_idx]
                        del raw_affil_items_list[affil_idx]

                        # Updating the raw-affiliations data of the country with the cleaned list of raw-affiliation items
                        if len(raw_affil_items_list)>1:
                            country_raw_affil_df.loc[idx_row, affiliation_col] = "; ".join(raw_affil_items_list)
                        elif len(raw_affil_items_list)==1:
                            country_raw_affil_df.loc[idx_row, affiliation_col] = raw_affil_items_list[0]
                        else:
                            country_raw_affil_df.loc[idx_row, affiliation_col] = bm_pg.EMPTY
        new_raw_affiliations_df = concat_dfs([new_raw_affiliations_df, country_raw_affil_df])
    return new_raw_affiliations_df


def _enhance_raw_affiliations_data(init_raw_addr_df, ids_dicts_list, co_cols_dic):
    """Adds hash-IDs and DOIs identifiers to help the user in the reduction 
    of the authors' affiliations not yet normalized and to identify the addresses 
    that need to be corrected.

    Args:
        init_raw_addr_df (dataframe): Initial data of raw affiliations of the corpus.
        ids_dicts_list (list): The list composed of the data (dict) of database ID \
        per publication ID and the data (dict) of the DOI per publication ID.
        co_cols_dic (dict): The dict giving the col names for coupling analysis process.
    Returns:
        (dataframe): The updated data of raw affiliations of the corpus.
    """
    # Setting useful column names aliases
    col_keys = ['hash_id_col','pub_id_col', 'doi_col', 'address_id_col',
                'countries_col', 'address_col', 'affiliations_col']
    (hash_id_col, pub_id_col, doi_col, address_id_col, countries_col,
     address_col, affiliations_col) = [co_cols_dic[key] for key in col_keys]

    init_ordered_columns = [pub_id_col, address_id_col, countries_col, address_col,
                            affiliations_col]
    final_ordered_columns = [hash_id_col, pub_id_col, doi_col, address_id_col, countries_col,
                             address_col, affiliations_col]

    # Setting hash-ID and DOI per publication data from args
    hash_ids_dict, dois_dict = ids_dicts_list

    raw_addr_df = pd.DataFrame(columns=final_ordered_columns)
    if not init_raw_addr_df.empty:
        init_raw_addr_df = init_raw_addr_df[init_ordered_columns]
        init_raw_addr_df = init_raw_addr_df.sort_values(by=[pub_id_col, address_id_col])
        data = []
        for _, row in init_raw_addr_df.iterrows():
            init_values_list = row.T.to_list()
            pub_id_str = row[pub_id_col]
            hash_id = hash_ids_dict[pub_id_str]
            pub_id_int = int(pub_id_str[5:])
            doi = dois_dict[pub_id_int]
            data.append([hash_id, pub_id_str, doi] + init_values_list[1:])
        raw_addr_df = pd.DataFrame(data, columns=final_ordered_columns)
    return raw_addr_df


def _select_addrs_to_normalize(addr_params, co_cols_dic, addr_paths, addr_progress_params, verbose):

    # Setting useful column names
    col_keys = ['pub_id_col', 'address_id_col', 'affiliations_col',
                'countries_col', 'final_pub_id_col']
    (pub_id_col, address_id_col, affiliations_col, countries_col,
     final_pub_id_col) = [co_cols_dic[key] for key in col_keys]
    norm_cols_list = [final_pub_id_col, address_id_col, countries_col, affiliations_col]

    # Setting parameters value from 'addr_params'
    print_params = addr_params[1]
    final_results_path, f_norm_affil_file_path, f_raw_affil_file_path = addr_paths

    # Building data of all addresses of Institute's publications from parsing addresses data
    institute_addr_params = addr_params + [final_results_path]
    return_tup = build_institute_addresses_data(institute_addr_params, progress_params=addr_progress_params,
                                                verbose=verbose)
    institute_pub_addr_df = return_tup[2]

    sub_institute_pub_addr_df = institute_pub_addr_df.copy()
    empty_raw_addr_df = pd.DataFrame()
    keep_norm_affil_df = pd.DataFrame(columns=norm_cols_list)
    if f_raw_affil_file_path.is_file():
        print_step_text(f"{bm_pg.TAB}- Selecting addresses with remaining raw-affiliations...", print_params)

        # Reading the previously built data of remaining raw-addresses
        init_raw_addr_df = pd.read_excel(f_raw_affil_file_path)

        # Building the list of tuple (publication-ID, address-ID) of addresses fully normalized
        # by identifying the publications' IDs with no remaining raw affiliation in the  e
        empty_raw_addr_df = init_raw_addr_df[init_raw_addr_df[affiliations_col]==bm_pg.EMPTY]
        empty_pub_ids = empty_raw_addr_df[pub_id_col].to_list()
        empty_address_ids = empty_raw_addr_df[address_id_col].to_list()
        empty_pub_addr_tups = list(zip(empty_pub_ids, empty_address_ids))

        # Dropping the rows of the addresses fully normalized from the Institute's addresses data per publication
        empty_rows_idx = []
        for row_idx, row in institute_pub_addr_df.iterrows():
            pub_addr_tup = (row[pub_id_col], row[address_id_col])
            if pub_addr_tup in empty_pub_addr_tups:
                empty_rows_idx.append(row_idx)
        sub_institute_pub_addr_df = institute_pub_addr_df.drop(empty_rows_idx)
        print_step_text(f"{bm_pg.TAB*2}- Addresses with remaining raw-affiliations selected",
                        print_params)

        if f_norm_affil_file_path.is_file():
            print_step_text(f"{bm_pg.TAB}- Selecting normalized affiliations of addresses "
                            "with no remaining raw-affiliations...", print_params)
            # Reading the previously built data of normalized affiliations
            init_norm_affil_df = pd.read_excel(f_norm_affil_file_path)

            other_raw_addr_df = init_raw_addr_df[init_raw_addr_df[affiliations_col]!=bm_pg.EMPTY]
            other_pub_ids = other_raw_addr_df[pub_id_col].to_list()
            other_address_ids = other_raw_addr_df[address_id_col].to_list()
            other_pub_addr_tups = list(zip(other_pub_ids, other_address_ids))

            other_rows = []
            for idx, row in init_norm_affil_df.iterrows():
                pub_addr_tup = (row[pub_id_col], row[address_id_col])
                if pub_addr_tup in other_pub_addr_tups:
                    other_rows.append(idx)
            keep_norm_affil_df = init_norm_affil_df.drop(other_rows)
            print_step_text(f"{bm_pg.TAB*2}- Normalized affiliations of addresses with no remaining "
                            "raw-affiliations selected", print_params)
    addr_dfs_list = [sub_institute_pub_addr_df, empty_raw_addr_df, keep_norm_affil_df]

    return addr_dfs_list


def _build_addrs_to_normalize(addr_params, addr_paths, co_cols_dic, ids_dicts_list,
                                step_text_dic, progress_params, verbose):
    # Setting parameters' value from args
    corpus_year, print_params, _, _, _, parsing_filenames_dict, dedup_affil_params_dic = addr_params
    addresses_to_correct_path, final_results_path = addr_paths[0], addr_paths[1]

    # Correcting false addresses in deduplication-parsing data as indicated by the user
    print_step_text("\nCorrecting false addresses...", print_params)
    dedup_params = [corpus_year, print_params, parsing_filenames_dict,
                    dedup_affil_params_dic, final_results_path, addresses_to_correct_path]
    correct_status = correct_dedup(dedup_params, ids_dicts_list)
    print_step_text(step_text_dic['correct_status'][correct_status], print_params)

    progress_callback, inter_progress, addr_progress_params = [None] * 3
    if progress_params:
        progress_callback, inter_progress = progress_params
        addr_progress_params = [progress_callback, inter_progress[0], inter_progress[1]]
    if progress_callback:
        progress_callback(inter_progress[0])

    # Selecting addresses of Institute's publications remaining to be normalized
    print_step_text("\nBuilding data of authors' addresses remaining to be analyzed "
                    "for affiliations normalization...", print_params)
    addr_dfs_list = _select_addrs_to_normalize(addr_params[0:6], co_cols_dic, addr_paths[1:],
                                               addr_progress_params, verbose)
    print_step_text(f"{bm_pg.TAB}- Data of authors' addresses remaining to be analyzed selected", print_params)

    if progress_callback:
        progress_callback(inter_progress[1])
    return addr_dfs_list


def _set_inter_progress(init_progress, final_progress, progress_fact):
    next_progress = init_progress + (final_progress - init_progress) * progress_fact
    return next_progress


def _set_step_text_dic():
    step_text_dic = {'correct_status'  : {True : (f"{bm_pg.TAB}- False addresses in deduplication-parsing "
                                                  "data corrected"),
                                          False: (f"{bm_pg.TAB}- No correction of false addresses "
                                                  "in deduplication-parsing data"),
                                         },
                     'raw_affils_empty': {True : {"1": f"{bm_pg.TAB}- No address remains to be analyzed",
                                                  "2": f"{bm_pg.TAB}- Normalized-affiliations data unchanged",
                                                  "3": (f"{bm_pg.TAB}- Normalized-affiliations data saved "
                                                        "with no remaining raw-affiliations\n"
                                                        f"{bm_pg.TAB}- File for correcting addresses by the user "
                                                        "deleted"),
                                                 },
                                          False: {"1": f"{bm_pg.TAB}- Addresses remain to be analyzed",
                                                  "2": (f"{bm_pg.TAB}- Normalized-affiliations data and remaining "
                                                        "raw-affiliations updated"),
                                                  "3": (f"{bm_pg.TAB}- Normalized-affiliations data saved with "
                                                        "remaining raw-affiliations\n"
                                                        f"{bm_pg.TAB}- File for correcting addresses by the user "
                                                        "available")
                                                 },
                                          },
                     'wrong_affil_types_empty':{True : {"1": (f"{bm_pg.TAB}- Correct useful data for normalization "
                                                              "of authors' affiliations available"),
                                                        "2": (f"{bm_pg.TAB}- Updating the analysis taking into "
                                                              "account previous collaborations analysis"),
                                                        "3": (f"{bm_pg.TAB*2}- Countries column added to the analysis "
                                                              "data"),
                                                        "4": (f"{bm_pg.TAB*2}- Unkept addresses-parts removed from "
                                                              "the data of remaining raw-affiliations"),
                                                        "5": (f"{bm_pg.TAB*2}- Data of the remaining raw-affiliations "
                                                              "enhanced with complementary info"),
                                                        "6": (f"{bm_pg.TAB*2}- Existing data of raw affiliations "
                                                              "updated"),
                                                        "7": (f"{bm_pg.TAB*2}- Existing data of normalized "
                                                              "affiliations updated"),
                                                       },
                                                False: {"1": (f"{bm_pg.TAB}- Wrong affiliations' types are set by "
                                                              "the user and affiliations' normalization is aborted"),
                                                       },
                                               },
                    }
    return step_text_dic


def _build_norm_raw_affil_data(raw_addr_dfs_list, affil_params_dics_list, co_cols_dic,
                               ids_dicts_list, print_params, step_text_dic, progress_params):

    print_step_text("\nUpdating analysis data of authors' addresses...", print_params)

    progress_callback, inter_progress, _final_progress, _inter_progress = [None] * 4
    if progress_params:
        progress_callback, inter_progress = progress_params
        _init_progress, _final_progress = inter_progress[1], inter_progress[2]
        _inter_progress = [_set_inter_progress(_init_progress, _final_progress, fact)
                           for fact in [0.75, 0.9]]

    # Setting useful column names
    col_keys = ['address_col', 'address_id_col', 'affiliations_col',
                'countries_col', 'final_pub_id_col', 'raw_affil_col']
    (address_col, address_id_col, affiliations_col, countries_col,
     final_pub_id_col, raw_affil_col) = [co_cols_dic[key] for key in col_keys]

    # Setting parameters values from args
    institute_pub_raw_addr_df, empty_raw_addr_df, keep_norm_affil_df = raw_addr_dfs_list
    dedup_affil_params_dic, co_affil_params_dic = affil_params_dics_list
    country_unkept_affil_file_path = co_affil_params_dic['unkept_affils_file_path']
    # Building countries, normalized affiliations and remaining raw-addresses data
    return_tup = bp_build_norm_and_raw_affils(institute_pub_raw_addr_df, affil_params_dic=dedup_affil_params_dic)
    sub_countries_df, sub_norm_affil_df, sub_raw_addr_df, wrong_affil_types_dict = return_tup

    # Initializing returned parameters
    norm_affil_df, raw_addr_df = keep_norm_affil_df, empty_raw_addr_df
    raw_addr_status = False
    wrong_affil_types_empty = not wrong_affil_types_dict
    _step_text_dic = step_text_dic['wrong_affil_types_empty']
    print_step_text(_step_text_dic[wrong_affil_types_empty]["1"], print_params)
    if wrong_affil_types_empty:
        if progress_callback:
            progress_callback(_inter_progress[0])
        print_step_text(_step_text_dic[wrong_affil_types_empty]["2"], print_params)

        # Adding countries column to normalized affiliations and remaining raw-addresses data
        norm_cols_list = [final_pub_id_col, address_id_col, countries_col, affiliations_col]
        sub_norm_affil_df = copy_dg_col_to_df(sub_norm_affil_df, sub_countries_df, norm_cols_list, countries_col)

        raw_cols_list = [final_pub_id_col, address_id_col, countries_col, address_col, affiliations_col]
        sub_raw_addr_df = copy_dg_col_to_df(sub_raw_addr_df, sub_countries_df, raw_cols_list, countries_col)
        if progress_callback:
            progress_callback(_inter_progress[1])
        print_step_text(_step_text_dic[wrong_affil_types_empty]["3"], print_params)

        # Removing unkept affiliations from remaining raw-addresses data
        cols_list = [countries_col, raw_affil_col, affiliations_col]
        sub_raw_addr_df = _clean_unkept_affil(sub_raw_addr_df, country_unkept_affil_file_path, cols_list)
        print_step_text(_step_text_dic[wrong_affil_types_empty]["4"],
                        print_params)
        sub_raw_addr_df = _enhance_raw_affiliations_data(sub_raw_addr_df, ids_dicts_list, co_cols_dic)
        print_step_text(_step_text_dic[wrong_affil_types_empty]["5"],
                        print_params)

        raw_addr_df = sub_raw_addr_df.copy()
        if not empty_raw_addr_df.empty:
            empty_raw_addr_df = empty_raw_addr_df[sub_raw_addr_df.columns]
            raw_addr_df = concat_dfs([empty_raw_addr_df, sub_raw_addr_df])
        raw_addr_df = raw_addr_df.sort_values(by=[final_pub_id_col, address_id_col])
        raw_addr_status = raw_addr_df[raw_addr_df[affiliations_col]!=bm_pg.EMPTY].empty
        print_step_text(_step_text_dic[wrong_affil_types_empty]["6"], print_params)

        norm_affil_df = sub_norm_affil_df.copy()
        if not keep_norm_affil_df.empty:
            norm_affil_df = concat_dfs([keep_norm_affil_df, sub_norm_affil_df])
        norm_affil_df = norm_affil_df.sort_values(by=[final_pub_id_col, address_id_col])
        print_step_text(_step_text_dic[wrong_affil_types_empty]["7"], print_params)
    if progress_callback:
        progress_callback(_final_progress)
    return norm_affil_df, raw_addr_df, wrong_affil_types_dict, raw_addr_status


def _set_norm_raw_affil_data(addr_dfs_list, ids_dicts_list, affil_params_dics_list, co_cols_dic,
                             step_text_dic, print_params, progress_params):
    institute_pub_raw_addr_df, empty_raw_addr_df, keep_norm_affil_df = addr_dfs_list

    print_step_text("\nChecking analysis data of authors' addresses...", print_params)
    init_raw_addr_status = institute_pub_raw_addr_df.empty
    print_step_text(step_text_dic['raw_affils_empty'][init_raw_addr_status]["1"], print_params)
    if init_raw_addr_status:
        raw_addr_status = True
        wrong_affil_types_dict = {}
        norm_affil_df = keep_norm_affil_df.copy()
        raw_addr_df = empty_raw_addr_df.copy()
    else:
        return_tup = _build_norm_raw_affil_data(addr_dfs_list, affil_params_dics_list, co_cols_dic,
                                                ids_dicts_list, print_params, step_text_dic, progress_params)
        norm_affil_df, raw_addr_df, wrong_affil_types_dict, raw_addr_status = return_tup
        print_step_text(step_text_dic['raw_affils_empty'][raw_addr_status]["1"], print_params)
    print_step_text(step_text_dic['raw_affils_empty'][raw_addr_status]["2"], print_params)
    return norm_affil_df, raw_addr_df, wrong_affil_types_dict, raw_addr_status


def _save_formatted_norm_raw_affil_data(format_params, norm_affil_df, raw_addr_df):
    corpus_year, affils_analysis_folder_path, norm_affil_file, raw_addr_file = format_params

    # Saving formatted data of normalized affiliations
    affils_df_title = 'norm_affils'
    sheet_name = 'Norm ' + corpus_year
    save_formatted_df_to_xlsx(affils_analysis_folder_path, norm_affil_file,
                              norm_affil_df, affils_df_title, sheet_name)

    # Saving formatted data of raw affiliations
    affils_df_title = 'raw_affils'
    sheet_name = 'Raw ' + corpus_year
    save_formatted_df_to_xlsx(affils_analysis_folder_path, raw_addr_file,
                              raw_addr_df, affils_df_title, sheet_name)


def _build_affils_and_geo_stat(stat_params, stat_paths, stat_dfs, stat_cols, progress_params):
    # Setting parameter values from args
    corpus_year, _, _, dedup_affil_params_dic = stat_params
    final_results_path, affils_analysis_folder_path, analysis_folder_path = stat_paths
    norm_affil_df, countries_df = stat_dfs
    progress_callback, inter_progress = progress_params
    affils_progress_params = [progress_callback, inter_progress[2], inter_progress[3]]

    # Building and saving affiliations stat data
    pub_ids_dict = build_pub_ids_dict(final_results_path, corpus_year, stat_cols)
    affil_types_file_path = dedup_affil_params_dic['affil_types_file_path']
    sub_paths_list = [final_results_path, affils_analysis_folder_path, affil_types_file_path]
    affils_stat_params = stat_params[0:3]
    build_and_save_affiliations_stat(norm_affil_df, sub_paths_list, pub_ids_dict,
                                     affils_stat_params, progress_param=affils_progress_params)

    # Building and saving geo stat data
    geo_stat_params = stat_params[0:3]
    geo_analysis_folder_name = build_and_save_geo_stat(geo_stat_params, countries_df,
                                                       norm_affil_df, analysis_folder_path)
    if progress_callback:
        progress_callback(inter_progress[4])
    return geo_analysis_folder_name


def _save_coupling_analysis_final_result(save_params_list):
    """Saves the results of the coupling analysis for the given data combination type 
    of corpus databases.

    The results are saved through the `save_final_results` function 
    imported from `bmfuncts.save_final_results` module.

    Args:
        save_params_list (list): The list composed of the 4 digits year of the corpus (str), \
        of the Institute's name (str), of the organization structure (dict) of the Institute \
        as set through the `set_org_params` function of the `bmfuncts.config_utils` module, \
        of the full path to working folder (path), and of the data combination type \
        of corpus databases (str).
    """
    status_values = len(bm_pg.RESULTS_TO_SAVE) * [False]
    results_to_save_dict = dict(zip(bm_pg.RESULTS_TO_SAVE, status_values))
    save_keys_list = ["countries", "continents", "affiliations", "institute_country"]
    for key in save_keys_list:
        results_to_save_dict[key] = True
    save_final_results(save_params_list, results_to_save_dict)


def coupling_analysis(params_list, progress_callback=None, verbose=False):
    """Performs the analysis of countries and authors affiliations of Institute publications 
    of a corpus.

    This is done through the following steps:

    1. Builds the addresses remaining to be normalized among only the addresses related to the \
    publications of the Institute through the `_build_addrs_to_normalize` internal function.
    2. Builds the data of normalized affiliations, of raw affiliations and of the wrong \
    affiliations types through the `_build_norm_raw_affil_data` internal function.
    3. Saves the data of normalized affiliations and the data of raw affiliations through the \
    `save_formatted_df_to_xlsx` function imported from the `bmfuncts.format_files` module.
    4. If no wrong affiliations type is found and no raw addresses remains:

        - Builds the publications statistics data per affiliations through the \
        `_build_and_save_affiliations_stat` internal function after setting the list of \
        Institute's publications IDs through the `build_pub_ids_dict` function \
        imported from  the `bmfuncts.read_final_results` module.

        - Builds the publications statistics data per country and per continent through \
        the `_build_and_save_geo_stat` internal function.

        - Saves the results of this analysis for the given data combination type \
        of corpus databases.

    Args:
        params_list (list): Composed of the 4 digits year of the corpus (str), \
        of the print parameters (list), of the Institute's name (str), \
        of the organization structure (dict) of the Institute \
        as set through the `set_org_params` function of the `bmfuncts.config_utils` module, \
        of the full path to working folder (path), \
        of the data combination type of corpuses databases (str), \
        of the dict giving the name of the parsing file for each parsed item, \
        of the dict giving the full paths to the Institute's files to use for \
        authors' affiliations parsing at parsing deduplication step \
        and of the dict giving the full paths to the Institute's complementary files \
        to use for authors' affiliations parsing at coupling analysis step.
        progress_callback (function): Function for updating ProgressBar \
        tkinter widget status (default: None).
        verbose (bool): Status of prints (default: False).
    Returns:
        (tup): (The full path (path) to the folder where results of coupling analysis are saved, \
        The full path (path) to folder where the results of the geographical analysis are saved, \
        The full path (path) to folder where the results of the collaborations analysis are saved, \
        The full path (path) to the file of countries-affiliations data, \
        The dict keyed by countries and valued by the list of the normalized affiliation types \
        to be corrected).
    """
    # Setting parameters values from params_list
    (corpus_year, print_params, institute, org_dict, wf_path, datatype, parsing_filenames_dict,
     dedup_affil_params_dic, co_affil_params_dic) = params_list

    # Setting useful files parameters
    final_results_path = set_results_folder_path(wf_path, datatype)
    files_list, folders_list, paths_list = _set_co_files_params(wf_path, corpus_year,
                                                                final_results_path)
    norm_affil_file, raw_addr_file = files_list
    (analysis_folder_path, affils_analysis_folder_path, addresses_to_correct_path,
     f_hash_ids_path, f_norm_affil_file_path, f_raw_affil_file_path) = paths_list

    # Setting useful column names
    co_cols_dic = _set_co_cols_dic(institute, org_dict)
    col_keys = ['hash_id_col', 'pub_id_col', 'doi_col', 'final_pub_id_col', 'final_doctype_col',
                'address_id_col', 'countries_col']
    (hash_id_col, pub_id_col, doi_col, final_pub_id_col, final_doctype_col,
     address_id_col, countries_col) = [co_cols_dic[key] for key in col_keys]

    # Setting parameters for optional 'progress_callback' function calls
    progress_params = None
    if progress_callback:
        init_progress, final_progress = 5, 100
        inter_progress = [_set_inter_progress(init_progress, final_progress, fact)
                          for fact in [0.2, 0.5, 0.8, 0.9, 0.98]]
        progress_params = [progress_callback, inter_progress]
        progress_callback(init_progress)

    # Building steps' texts
    step_text_dic = _set_step_text_dic()

    # Building data of hash-ID and DOI per publication
    ids_params = [corpus_year, parsing_filenames_dict, final_results_path]
    identifiers_cols = [hash_id_col, pub_id_col, doi_col]
    ids_dicts_list = _built_co_pub_identifiers_data(ids_params, f_hash_ids_path, identifiers_cols)

    # Selecting addresses of Institute's publications remaining to be normalized
    # taking into account the history of the previously normalized ones
    addr_params = [corpus_year, print_params, institute, org_dict, wf_path,
                   parsing_filenames_dict, dedup_affil_params_dic]
    addr_paths = [addresses_to_correct_path, final_results_path,
                  f_norm_affil_file_path, f_raw_affil_file_path]
    addr_dfs_list = _build_addrs_to_normalize(addr_params, addr_paths, co_cols_dic, ids_dicts_list,
                                              step_text_dic, progress_params, verbose)

    # Setting the data of normalized affiliations and remaining raw affiliations
    affil_params_dics_list = [dedup_affil_params_dic, co_affil_params_dic]
    return_tup = _set_norm_raw_affil_data(addr_dfs_list, ids_dicts_list, affil_params_dics_list, co_cols_dic,
                                          step_text_dic, print_params, progress_params)
    norm_affil_df, raw_addr_df, wrong_affil_types_dict, raw_addr_status = return_tup
    countries_df = norm_affil_df[[final_pub_id_col, address_id_col, countries_col]]
    if raw_addr_status:
        remove_file(addresses_to_correct_path)

    # Saving formatted df of normalized and raw affiliations
    format_params = [corpus_year, affils_analysis_folder_path, norm_affil_file, raw_addr_file]
    _save_formatted_norm_raw_affil_data(format_params, norm_affil_df, raw_addr_df)
    print_step_text(step_text_dic['raw_affils_empty'][raw_addr_status]["3"], print_params)

    geo_analysis_folder_name = ""
    if not wrong_affil_types_dict:
        if raw_addr_status:
            # Building affiliations and geo stats
            stat_params = [corpus_year, print_params, institute, dedup_affil_params_dic]
            stat_paths = [final_results_path, affils_analysis_folder_path, analysis_folder_path]
            stat_dfs = [norm_affil_df, countries_df]
            stat_cols = [final_pub_id_col, final_doctype_col]
            geo_analysis_folder_name = _build_affils_and_geo_stat(stat_params, stat_paths, stat_dfs,
                                                                  stat_cols, progress_params)
            status_txt = "Full results of coupling analysis"
        else:
            status_txt = "Results without computed statistics"

        # Saving coupling analysis results as final results
        save_params_list = [corpus_year, institute, org_dict, wf_path, datatype]
        _save_coupling_analysis_final_result(save_params_list)
        print_step_text(f"\n{status_txt} saved as final results", print_params)

    return_folders_list = folders_list + [geo_analysis_folder_name]
    return_paths_list = [addresses_to_correct_path, f_raw_affil_file_path]
    return_tup = (wrong_affil_types_dict, raw_addr_status, return_folders_list, return_paths_list)
    if progress_callback:
        progress_callback(final_progress)
    return return_tup
