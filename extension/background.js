//clean up pattern, also used in another file, attempt to reduce redundancy
const YOUTUBE_PATTERN = /youtube\.com\/(watch|shorts|live)|youtu\.be\//; 

function isYouTubeUrl(url) {
  return Boolean(url && YOUTUBE_PATTERN.test(url));
}

// Open side panel when the extension icon is clicked
chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });


async function updateSidePanelForTab(tab) {
  if (!tab?.id) return;

  const enabled = isYouTubeUrl(tab.url);
  //await - asynchronous function
  await chrome.sidePanel.setOptions({ 
    tabId: tab.id, // each tab will have its own side panel state
    path: "sidepanel.html", //side panel will load sidepath.html 
    enabled, //side panel is enabled for this tab
  });
}

//runs during tab changes and navigations
function notifyPanelOfNavigation(tab) {
  if (!isYouTubeUrl(tab.url)) return;

  chrome.runtime.sendMessage({
    type: "YOUTUBE_NAVIGATED",
    tabId: tab.id,  
    url: tab.url,
  }).catch(() => {});// ignore errors 
}

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (!tab?.url && !changeInfo.url) return; //if no url is known yet, ignore event

  //not changeInfo.url holds most current navigation event
  const url = changeInfo.url || tab.url;
  const currentTab = { ...tab, id: tabId, url };

  await updateSidePanelForTab(currentTab);

  if (changeInfo.url || changeInfo.status === "complete") {
    notifyPanelOfNavigation(currentTab);
  }
});

//update side panel first, once this has been updated notify panel of navigation for new data processing
chrome.tabs.onActivated.addListener(async (activeInfo) => {
  try {
    const tab = await chrome.tabs.get(activeInfo.tabId);
    await updateSidePanelForTab(tab);
    notifyPanelOfNavigation(tab);
  } catch (_) {
    // Tab may have closed before lookup
  }
});

