"""Read only the lab's KEV/EPSS example and its optional missing-data control.

Run after the KEV import and manual EPSS exercise. No live score retrieval.
No credentials, tenant data, object IDs, descriptions or API errors are emitted.
"""
from datetime import datetime, timezone
import json
import logging
import os
import sys

from pycti import OpenCTIApiClient, Vulnerability

CVE = 'CVE-2021-44228'
CONTROL = 'CVE-2099-9999999'
QUERY = '''query TriageReadback($example: String!, $control: String!) {
  about { version }
  example: vulnerability(id: $example) {
    name x_opencti_cisa_kev x_opencti_epss_score x_opencti_epss_percentile
  }
  control: vulnerability(id: $control) {
    name x_opencti_epss_score x_opencti_epss_percentile
  }
}'''


def main():
    url = os.environ.get('OPENCTI_URL')
    if url != 'http://opencti:8080' or not os.environ.get('OPENCTI_TOKEN'):
        sys.exit('Use the isolated lab worker with its existing credentials.')
    logging.disable(logging.CRITICAL)
    try:
        api = OpenCTIApiClient(url, os.environ['OPENCTI_TOKEN'], log_level='ERROR')
        result = api.query(QUERY, {'example': Vulnerability.generate_id(CVE),
                                   'control': Vulnerability.generate_id(CONTROL)})
        if result.get('errors') or not result.get('data'):
            sys.exit('Check the lab worker permissions and GraphQL schema.')
        data = result['data']
        version = data['about']['version']
        cve, control = data['example'], data['control']
        if not cve or cve['name'] != CVE or cve['x_opencti_cisa_kev'] is not True:
            sys.exit('Missing KEV example. Check the CISA import and read permissions.')
        score, percentile = cve['x_opencti_epss_score'], cve['x_opencti_epss_percentile']
        if any(type(x) not in (float, int) or not 0 <= x <= 1 for x in (score, percentile)):
            sys.exit('Missing or invalid EPSS data. Check manual enrichment and its Work.')
        if control and (control['name'] != CONTROL or control['x_opencti_epss_score'] is not None
                        or control['x_opencti_epss_percentile'] is not None):
            sys.exit('Unexpected control result. Check the synthetic fixture.')
        print('Read-only OpenCTI', version, datetime.now(timezone.utc).date(), 'UTC')
        print(json.dumps({'cve': CVE, 'kev': True, 'epss': score, 'percentile': percentile}))
        print('Synthetic control: both fields null' if control else 'Synthetic control: not visible, skipped')
        print('Stored values only. Source date and local asset status require separate evidence.')
    except Exception as error:
        sys.exit('Read-back failed. Check lab health and access (' + type(error).__name__ + ').')


if __name__ == '__main__':
    main()
