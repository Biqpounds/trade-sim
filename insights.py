"""Turn already-measured fictional facts into short educational sentences."""
from trends import analyze_samples
from valuation import format_value

METHOD_VERSION = 'five-sample-rules-and-templates-v1'
NOTICE = 'Educational use only; not financial advice.'


def explain_analysis(analysis):
    """Use the same in-memory window, never a second database query."""
    if not isinstance(analysis, dict) or 'samples' not in analysis:
        raise ValueError('An explanation needs a validated analysis.')
    # Recheck these five small inputs so contradictory facts cannot become prose.
    if analysis != analyze_samples(analysis['samples']):
        raise ValueError('The explanation facts do not match their samples.')
    if analysis['count'] < 5:
        return {
            'summary': f"{analysis['count']} of 5 required samples are available.",
            'explanation': 'This window is incomplete. A pattern cannot be assigned yet.',
            'concept': 'Missing evidence should remain missing rather than being filled with guesses.',
            'reflection': 'Why might an explanation change when more observations become available?',
            'notice': NOTICE, 'range_cents': None,
        }

    prices = [sample['price_cents'] for sample in analysis['samples']]
    label = analysis['label']
    explanation = analysis['reason'] + f" The latest sample is {analysis['average_relation']} the exact average."
    if label in ('Rising', 'Falling'):
        explanation += ' Unchanged steps are allowed.'
    if prices[-1] == analysis['average_cents'] and analysis['average_relation'] != 'equal to':
        explanation += ' The rounded amounts look equal, but the exact average differs by a fraction of a cent.'
    concepts = {
        'Mixed': 'The path and the first and last prices describe different things: a positive overall change can still contain decreases.',
        'Flat': 'Flat means every selected price is equal. Matching endpoints alone would not be enough.',
        'Rising': 'An average summarizes this window. It does not tell us what the next observation will be.',
        'Falling': 'An average summarizes this window. It does not tell us what the next observation will be.',
    }
    return {
        'summary': f"{label}: these five samples begin at {format_value(prices[0])} and end at {format_value(prices[-1])}, a {analysis['percent_change']} change.",
        'explanation': explanation,
        'concept': concepts[label],
        'reflection': 'How does comparing neighboring samples differ from comparing only the endpoints?',
        'notice': NOTICE, 'range_cents': max(prices) - min(prices),
    }
