<?php
$menuEntries = Array(
	Array('text' => 'Show Manager', 'type' => 'status', 'page' => 'app.php', 'wrap' => 1),
);

foreach ($menuEntries as $entry)
{
	if ($entry['type'] != $menu)
		continue;

	printf("<li><a href='plugin.php?plugin=%s&page=%s'>%s</a></li>\n",
		$plugin, $entry['page'], $entry['text']);
}

// Optional Show Manager panel on FPP's home page (System tab → FPP home page).
// Off unless ShowManagerHome.config says otherwise; see home.php.
if ($menu == 'status' && ($_SERVER['SCRIPT_NAME'] ?? '') === '/index.php') {
	$smHome = @json_decode(@file_get_contents('/home/fpp/media/config/ShowManagerHome.config') ?: '', true);
	if (is_array($smHome) && !empty($smHome['panel'])) {
		printf("<script src='plugin.php?plugin=%s&page=home.php&nopage=1&v=%d' defer></script>\n",
			$plugin, @filemtime(__DIR__ . '/home.php'));
	}
}
?>
