/**
 * BOB state hub pages: [bob_state_page state="iowa"]
 * Shows the page GitHub builds from Airtable (research836/bob-dashboards, docs/state-pages/).
 * Fetched on the server, so the text is part of the page for visitors and Google alike.
 * Keeps the last good copy: if GitHub is ever unreachable, the page shows that copy instead of going blank.
 * Clearing the WP Rocket cache also makes these pages re-fetch from GitHub.
 */
add_shortcode( 'bob_state_page', function ( $atts ) {
	$a    = shortcode_atts( array( 'state' => '' ), $atts );
	$slug = sanitize_title( $a['state'] );
	if ( ! $slug ) {
		return '';
	}
	$key  = 'bob_state_page_' . $slug;
	$html = get_transient( $key );
	if ( false === $html ) {
		$res = wp_remote_get( 'https://research836.github.io/bob-dashboards/state-pages/' . $slug . '.html', array( 'timeout' => 8 ) );
		if ( ! is_wp_error( $res ) && 200 === wp_remote_retrieve_response_code( $res ) ) {
			$body = wp_remote_retrieve_body( $res );
			if ( strlen( $body ) > 5000 && false !== strpos( $body, 'Dog breeders in' ) ) {
				$html = $body;
				update_option( 'bob_state_page_backup_' . $slug, $html, false );
				set_transient( $key, $html, 6 * HOUR_IN_SECONDS );
			}
		}
		if ( false === $html ) {
			$html = get_option( 'bob_state_page_backup_' . $slug, '' );
			set_transient( $key, $html, 15 * MINUTE_IN_SECONDS );
		}
	}
	return $html;
} );

add_action( 'after_rocket_clean_domain', function () {
	global $wpdb;
	$wpdb->query( "DELETE FROM {$wpdb->options} WHERE option_name LIKE '\\_transient\\_bob\\_state\\_page\\_%' OR option_name LIKE '\\_transient\\_timeout\\_bob\\_state\\_page\\_%'" );
} );
