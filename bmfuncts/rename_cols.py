"""Module of useful functions for setting columns names of dataframes.
"""

__all__ = ['build_col_conversion_dic',
           'set_homonym_col_names',
           'set_otp_col_names',
           'set_final_col_names',
           #'set_if_col_names',
           'set_col_attr',
          ]

# Standard Library imports
from itertools import chain as itt_chain

# local imports
import bmfuncts.employees_globals as bm_eg
import bmfuncts.pub_globals as bm_pg


def build_col_conversion_dic(institute, org_dict):
    """Builds a dict for setting the final column names given the initial values 
    of 3 lists of column names.

    Args:
        institute (str): The Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (tup): Composed of the dict for renaming the specific columns of the data \
        of the publications' list with one row per author that has not been identified \
        as Institute's employee, of the dict for renaming the specific columns of the data \
        of the merged employees' information with the publications' list with one row \
        per Institute's author and of the dict for renaming the columns of all the results' data.
    Notes:
        ToDo: Lines 71 to 121 values to be partially set in pub_globals.
    """

    # Setting institute's parameters
    dpt_col_list = list(org_dict['dpts_info'].keys())
    inst_col_list = org_dict['affils_info']['institute_cols']

    init_orphan_col_list = list(itt_chain([bm_pg.COL_HASH['hash_id']],
                                          bm_pg.COL_NAMES['auth_inst'][:5],
                                          inst_col_list,
                                          [bm_pg.COL_NAMES['authors'][2]],
                                          bm_pg.COL_NAMES['articles'][1:11],
                                          [bm_pg.COL_NAMES_ADD['corpus_year']],
                                          [bm_pg.COL_NAMES_ADD['full_name'],
                                           bm_pg.COL_NAMES_ADD['last_name'],
                                           bm_pg.COL_NAMES_ADD['first_name']]))

    init_merge_col_list = list(itt_chain(init_orphan_col_list,
                                         [bm_pg.COL_NAMES_ADD['homonym']],
                                         list(bm_eg.EMPLOYEES_USEFUL_COLS.values()),
                                         list(bm_eg.EMPLOYEES_ADD_COLS.values()),
                                         [bm_pg.COL_NAMES_ADD['author_type'],
                                          bm_pg.COL_NAMES_ADD['liste biblio']]))

    init_bm_col_list = list(itt_chain(init_merge_col_list,
                                      [bm_pg.COL_NAMES_ADD['nom prénom liste'],
                                       bm_pg.COL_NAMES_ADD['liste auteurs'],
                                       bm_pg.COL_NAMES_ADD['nom prénom'] + institute],
                                      [bm_pg.COL_NAMES_ADD['list OTP'],
                                       bm_pg.COL_NAMES_ADD['IF en cours'],
                                       bm_pg.COL_NAMES_ADD['IF année publi']],
                                      dpt_col_list))

    # Lines 71 to 121 values to be partially set in pub_globals
    final_bm_col_list = list(itt_chain(["Hash_id",
                                        "Pub_id",
                                        "Auteur_id",
                                        "Adresse",
                                        "Pays",
                                        "Affiliations"],
                                       inst_col_list,
                                       ["Co_auteur " + institute,
                                        "Premier auteur",
                                        "Année de publication finale",
                                        "Journal",
                                        "Volume",
                                        "Page",
                                        "DOI",
                                        "Type du document",
                                        "Langue",
                                        "Titre",
                                        "ISSN",
                                        "Année de première publication"],
                                       [bm_pg.COL_NAMES_ADD['full_name'],
                                        bm_pg.COL_NAMES_ADD['last_name'],
                                        bm_pg.COL_NAMES_ADD['first_name']],
                                       ["Homonymes",
                                        "Matricule",
                                        "Nom",
                                        "Prénom",
                                        "Genre",
                                        "Nationalité",
                                        "Catégorie de salarié",
                                        "Statut de salarié",
                                        "Qualification classement",
                                        "Date début contrat",
                                        "Date dernière entrée",
                                        "Date de fin de contrat",
                                        "Dept",
                                        "Serv",
                                        "Labo",
                                        "Affiliation",
                                        "Date de naissance",
                                        "Tranche d'age (5 ans)"],
                                       list(bm_eg.EMPLOYEES_ADD_COLS.values()),
                                       [bm_pg.COL_NAMES_ADD['author_type'],
                                        bm_pg.COL_NAMES_ADD['liste biblio'],
                                        bm_pg.COL_NAMES_ADD['nom prénom liste'],
                                        bm_pg.COL_NAMES_ADD['liste auteurs'],
                                        bm_pg.COL_NAMES_ADD['nom prénom'] + institute],
                                       [bm_pg.COL_NAMES_ADD['list OTP'],
                                        bm_pg.COL_NAMES_ADD['IF en cours'],
                                        bm_pg.COL_NAMES_ADD['IF année publi']],
                                       dpt_col_list))

    all_col_rename_dic = dict(zip(init_bm_col_list, final_bm_col_list))
    final_merge_col_list = [all_col_rename_dic[col] for col in init_merge_col_list]
    merge_col_rename_dic = dict(zip(init_merge_col_list, final_merge_col_list))
    final_orphan_col_list = [all_col_rename_dic[col] for col in init_orphan_col_list]
    orphan_col_rename_dic = dict(zip(init_orphan_col_list, final_orphan_col_list))

    return orphan_col_rename_dic, merge_col_rename_dic, all_col_rename_dic


def set_homonym_col_names(institute, org_dict):
    """Sets the dict for setting the final column names to be used for building 
    the dataframe for homonyms solving by the user.

    This is done through the `build_col_conversion_dic` function of 
    the same module.

    Args:
        institute (str): The Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (dict): To be used for setting the final column names \
        of the dataframe built for homonyms solving by the user.
    """
    # Setting useful col names
    col_rename_tup = build_col_conversion_dic(institute, org_dict)
    all_col_rename_dic = col_rename_tup[2]

    homonyms_col_dic_init = {'hash_id'       : bm_pg.COL_HASH['hash_id'],
                             'pub_id'        : bm_pg.COL_NAMES['pub_id'],
                             'corpus_year'   : bm_pg.COL_NAMES_ADD['corpus_year'],
                             'final_year'    : bm_pg.COL_NAMES['articles'][2],
                             'inst_author'   : bm_pg.COL_NAMES['authors'][2],
                             'all_authors'   : bm_pg.COL_NAMES_ADD['liste auteurs'],
                             'first_author'  : bm_pg.COL_NAMES['articles'][1],
                             'title'         : bm_pg.COL_NAMES['articles'][9],
                             'journal'       : bm_pg.COL_NAMES['articles'][3],
                             'doc_type'      : bm_pg.COL_NAMES['articles'][7],
                             'doi'           : bm_pg.COL_NAMES['articles'][6],
                             'full_ref'      : bm_pg.COL_NAMES_ADD['liste biblio'],
                             'issn'          : bm_pg.COL_NAMES['articles'][10],
                             'author_id'     : bm_pg.COL_NAMES['auth_inst'][1],
                             'matricul'      : bm_eg.EMPLOYEES_USEFUL_COLS['matricule'],
                             'last_name'     : bm_eg.EMPLOYEES_USEFUL_COLS['name'],
                             'first_name'    : bm_eg.EMPLOYEES_USEFUL_COLS['first_name'],
                             'author_type'   : bm_pg.COL_NAMES_ADD['author_type'],
                             'dpt'           : bm_eg.EMPLOYEES_USEFUL_COLS['dpt'],
                             'serv'          : bm_eg.EMPLOYEES_USEFUL_COLS['serv'],
                             'lab'           : bm_eg.EMPLOYEES_USEFUL_COLS['lab'],
                             'empl_full_name': bm_eg.EMPLOYEES_ADD_COLS['employee_full_name'],
                             'homonym'       : bm_pg.COL_NAMES_ADD['homonym'],
                             }

    homonyms_col_list = [all_col_rename_dic[name] for _, name in homonyms_col_dic_init.items()]
    homonyms_col_dic = dict(zip(homonyms_col_dic_init.keys(), homonyms_col_list))
    return homonyms_col_dic


def set_otp_col_names(institute, org_dict):
    """Sets the dict for setting the final column names to be used for building 
    the dataframes for OTPs attribution by the user.

    This is done through the `build_col_conversion_dic` function of 
    the same module.

    Args:
        institute (str): The Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (dict): To be used for setting the final column names of the \
        dataframes built for OTPs attribution by the user.
    """
    # Setting institute's parameters
    dpt_col_list = list(org_dict['dpts_info'].keys())

    # Setting useful col names
    col_rename_tup = build_col_conversion_dic(institute, org_dict)
    all_col_rename_dic = col_rename_tup[2]

    otp_col_dic_init = {'hash_id'           : bm_pg.COL_HASH['hash_id'],
                        'pub_id'            : bm_pg.COL_NAMES['pub_id'],
                        'corpus_year'       : bm_pg.COL_NAMES_ADD['corpus_year'],
                        'final_year'        : bm_pg.COL_NAMES['articles'][2],
                        'first_author'      : bm_pg.COL_NAMES['articles'][1],
                        'institute_authors' : bm_pg.COL_NAMES_ADD['nom prénom liste'],
                        'all_authors'       : bm_pg.COL_NAMES_ADD['liste auteurs'],
                        'title'             : bm_pg.COL_NAMES['articles'][9],
                        'journal'           : bm_pg.COL_NAMES['articles'][3],
                        'doc_type'          : bm_pg.COL_NAMES['articles'][7],
                        'doi'               : bm_pg.COL_NAMES['articles'][6],
                        'full_ref'          : bm_pg.COL_NAMES_ADD['liste biblio'],
                        'issn'              : bm_pg.COL_NAMES['articles'][10],
                        'author_id'         : bm_pg.COL_NAMES['auth_inst'][1],
                        'matricul'          : bm_eg.EMPLOYEES_USEFUL_COLS['matricule'],
                        'institute_author'  : bm_pg.COL_NAMES_ADD['nom prénom'] + institute,
                        'dpt'               : bm_eg.EMPLOYEES_USEFUL_COLS['dpt'],
                        'serv'              : bm_eg.EMPLOYEES_USEFUL_COLS['serv'],
                        'lab'               : bm_eg.EMPLOYEES_USEFUL_COLS['lab'],
                       }
    otp_col_list = [all_col_rename_dic[name] for _, name in otp_col_dic_init.items()]
    otp_col_dic = dict(zip(otp_col_dic_init.keys(), otp_col_list))
    for dpt_col in dpt_col_list:
        otp_col_dic[dpt_col] = dpt_col
    otp_col_dic['otp_list'] = bm_pg.COL_NAMES_ADD['list OTP']

    return otp_col_dic


def set_final_col_names(institute, org_dict):
    """Sets the dict for setting the final column names to be used for building 
    the final publications' list dataframe.

    This is done through the `build_col_conversion_dic` function 
    of the same module.

    Args:
        institute (str): The Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
    Returns:
        (tup): (dict to be used for setting the final \
        column names of the final publications' list dataframe, \
        list of the final column names of the departments).
    """
    # Setting institute's parameters
    dpt_col_list = list(org_dict['dpts_info'].keys())

    #  Setting useful col names
    col_rename_tup = build_col_conversion_dic(institute, org_dict)
    all_col_rename_dic = col_rename_tup[2]

    final_col_dic_init = {'hash_id'           : bm_pg.COL_HASH['hash_id'],
                          'pub_id'            : bm_pg.COL_NAMES['pub_id'],
                          'corpus_year'       : bm_pg.COL_NAMES_ADD['corpus_year'],
                          'final_year'        : bm_pg.COL_NAMES['articles'][2],
                          'first_author'      : bm_pg.COL_NAMES['articles'][1],
                          'institute_authors' : bm_pg.COL_NAMES_ADD['nom prénom liste'],
                          'all_authors'       : bm_pg.COL_NAMES_ADD['liste auteurs'],
                          'title'             : bm_pg.COL_NAMES['articles'][9],
                          'journal'           : bm_pg.COL_NAMES['articles'][3],
                          'doc_type'          : bm_pg.COL_NAMES['articles'][7],
                          'doi'               : bm_pg.COL_NAMES['articles'][6],
                          'full_ref'          : bm_pg.COL_NAMES_ADD['liste biblio'],
                          'issn'              : bm_pg.COL_NAMES['articles'][10],
                         }

    final_col_list = [all_col_rename_dic[name] for _, name in final_col_dic_init.items()]
    final_col_dic = dict(zip(final_col_dic_init.keys(), final_col_list))
    for dpt_col in dpt_col_list:
        final_col_dic[dpt_col] = dpt_col
    final_col_dic['otp'] = bm_pg.COL_NAMES_ADD['list OTP']

    # Setting the final dept column names in case of getting changed
    # in this function from initial 'dpt_col_list' list
    final_depts_col_list = [final_col_dic[dpt_col] for dpt_col in dpt_col_list]

    return final_col_dic, final_depts_col_list


#def set_if_col_names(institute, org_tup):
#    """Sets the dict for setting the final column names, including 
#    columns specific to impact-factors, to be used for updating the 
#    final publications' list dataframe with impact factors values.
#
#    This is done through the `set_final_col_names` function of 
#    the same module.
#
#    Args:
#        institute (str): The Institute's name.
#        org_tup (tup): The tuple of the organization structure \
#        of the Institute.
#    Returns:
#        (dict): To be used for updating the final publications' list \
#        dataframe with impact factors values.
#    """
#    if_maj_col_dic, _ = set_final_col_names(institute, org_tup)
#    if_maj_col_dic['current_if']  = bm_pg.COL_NAMES_ADD['IF en cours']
#    if_maj_col_dic['pub_year_if'] = bm_pg.COL_NAMES_ADD['IF année publi']
#
#    return if_maj_col_dic


def set_col_attr(institute, org_dict, columns_list):
    """Sets the dict for setting the final column attributes 
    in terms of width and alignment to be used for formating 
    dataframes before openpyxl save.

    The final column names are got through the 
    `build_col_conversion_dic` internal function.

    Args:
        institute (str): The Institute's name.
        org_dict (dict): The organization structure of the Institute as set \
        through the `set_org_params` function of the `bmfuncts.config_utils` module.
        columns_list (): The full list of column names (str) \
        to be used as keys in the dict to be returned.
    Returns:
        (tup): (dict to be used for setting the final column \
        attributes for formating dataframes before openpyxl save, \
        list of the final column names that have attributes).
    """

    # Setting institute's parameters
    dpt_col_list = list(org_dict['dpts_info'].keys())

    #  Setting useful col names
    col_rename_tup = build_col_conversion_dic(institute, org_dict)
    all_col_rename_dic = col_rename_tup[2]

    init_col_attr   = {bm_pg.COL_HASH['hash_id']                 : [25, "center"],
                       bm_pg.COL_NAMES['pub_id']                 : [20, "center"],
                       bm_pg.COL_NAMES_ADD['nom prénom liste']   : [40, "left"],
                       bm_pg.COL_NAMES_ADD['liste auteurs']      : [40, "left"],
                       bm_pg.COL_NAMES['authors'][1]             : [15, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['matricule']  : [15, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['name']       : [20, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['first_name'] : [20, "center"],
                       bm_pg.COL_NAMES['articles'][9]            : [40, "left"],
                       bm_pg.COL_NAMES['articles'][1]            : [20, "center"],
                       bm_pg.COL_NAMES_ADD['IF en cours']        : [15, "center"],
                       bm_pg.COL_NAMES_ADD['IF année publi']     : [15, "center"],
                       bm_pg.COL_NAMES['articles'][6]            : [20, "left"],
                       bm_pg.COL_NAMES['articles'][10]           : [15, "center"],
                       bm_pg.COL_NAMES['articles'][2]            : [15, "center"],
                       bm_pg.COL_NAMES['articles'][3]            : [40, "left"],
                       bm_pg.COL_NAMES['articles'][7]            : [20, "center"],
                       bm_pg.COL_NAMES_ADD['corpus_year']        : [15, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['dpt']        : [15, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['serv']       : [15, "center"],
                       bm_eg.EMPLOYEES_USEFUL_COLS['lab']        : [15, "center"],
                       bm_pg.COL_NAMES_ADD['liste biblio']       : [55, 'left'],
                       bm_pg.COL_NAMES_ADD['homonym']            : [20, "center"],
                       bm_pg.COL_NAMES_ADD['list OTP']           : [75, "center"],
                      }
    for dpt_col in dpt_col_list:
        init_col_attr[dpt_col] = [10, "center"]

    set_col_list = [all_col_rename_dic[key] for key in init_col_attr.keys()]
    col_attr_list = list(init_col_attr.values())
    final_col_attr_dict = dict(zip(set_col_list, col_attr_list))

    # Managing not-yet set columns
    for col in columns_list:
        if col in set_col_list:
            continue
        final_col_attr_dict[col] = [15, "center"]

    return final_col_attr_dict
