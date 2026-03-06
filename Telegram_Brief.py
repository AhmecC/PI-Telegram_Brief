import requests, numpy as np, sys, telebot, feedparser
bot = telebot.TeleBot('')
googleWeather_KEY = ''
tflPrimary_KEY, tflSecondaryKEY = '', ''
command = sys.argv[1]


def toSend_formatter(toSend):
    for i in "\_*[],()~>#+-_=|!.'":
        toSend = str(toSend).replace(i, f"\\{i}")  # --- Message must be formatted with backslashes for these characters
    return toSend










########## ---------------------------------------- GoogleNews RSS ---------------------------------------- ##########
newsFeed = {'🚢':
                {'RSS': 'https://news.google.com/rss/search?q=tanker+OR+oil+tradewinds+when:1d&hl=en-GB&gl=GB&ceid=GB:en',
                'Limit': 2},
            '🏦': 
                {'RSS': 'https://news.google.com/rss/search?q=economy+OR+inflation+OR+finance+OR+interest+the+guardian+when:1d&hl=en-GB&gl=GB&ceid=GB:en',
                'Limit': 2},
            '🤖': 
                {'RSS': 'https://news.google.com/rss/search?q=technology+OR+tech&hl=en-GB&gl=GB&ceid=GB:en',
                'Limit': 1}}



def news_Retreiver():    
    news_toSend = "HEADLINES\n\n"
    for _, METADATA in newsFeed.items():
        feed = feedparser.parse(METADATA['RSS'])
        for f in feed.entries[:METADATA['Limit']]:
            title, link = f.get('title').split('-'), f.get('link')
            res = requests.get(link, allow_redirects=True, timeout=10)
            news_toSend += f"{_} {toSend_formatter(title[0])} \\- [{toSend_formatter(title[-1][1:])}]({toSend_formatter(link)})\n"
    return news_toSend










########## ---------------------------------------- Google WeatherAPI ---------------------------------------- ##########
def weather_healthCheck():
    """Given bounds, determine if weather factors prompt action"""

    lat, long = ,
    url = f"https://weather.googleapis.com/v1/forecast/hours:lookup?key={googleWeather_KEY}&hours=12&location.latitude={lat}&location.longitude={long}"
    responseWEATHER = requests.get(url).json()
    focusWEATHER = [responseWEATHER['forecastHours'][x] for x in [0,1,5,10,11]] # --- hours when active

    avg_Temp = np.round(np.average([x['feelsLikeTemperature']['degrees'] for x in responseWEATHER['forecastHours']]), 2)
    avg_windSpeed = np.round(np.average([x['wind']['speed']['value'] for x in responseWEATHER['forecastHours']]), 2)
    avg_uvIndex = np.round(np.average([x['uvIndex'] for x in focusWEATHER]), 2)
    avg_rainProbability = np.round(np.average([x['precipitation']['probability']['percent'] for x in focusWEATHER]), 2)

    message = ""
    if avg_uvIndex > 3:
        message += "🕶️"
    if avg_rainProbability > 30:
        message += "☂️"
    if avg_Temp < 10 or avg_windSpeed > 40:
        message += "❄️"
    elif avg_Temp < 16 or avg_windSpeed > 25:
        message += "🍂"
    message += f' \\| {toSend_formatter(avg_Temp)}°'

    return message










########## ---------------------------------------- TFL WeatherAPI ---------------------------------------- ##########
# 10: Good Service, 9: Minor Delays, 7: Reduced Service, 1: Closed, 2 - Suspended, 6: Severe Delays, 3: Part Suspended

tflData = {
    'DLR_terminus': [[''], ['']],
    'District_terminus': [[''], ['', '', '']],
    'focus_stopPoints': ['', '', '', '', '', '']
          }

def severityValidator(line, direction, lineStatus):
    type = 0 if direction == 'inbound' else -1
    lineAmd = line + '_terminus'

    statuses = sorted([x['statusSeverity'] for x in lineStatus], reverse=True)
    affectedRoutes = [x.get('disruption', {}).get('affectedRoutes') for x in lineStatus][0]
    focus_affectedRoutes = [x['routeSectionNaptanEntrySequence'] for x in affectedRoutes
                                if x['direction'] == direction
                                and x['originationName'] in tflData[lineAmd][type]
                                and x['destinationName'] in tflData[lineAmd][type+1]
                            ] if affectedRoutes else None

    for code in statuses:
        if code in [10, 9, 7]:
            return 0, f"{line} Service is Good"   
        elif code in [1, 2]:
            return 1, f"No/Limited {line} Service"   

        elif code in [3, 5, 6]:  # --- Partial Closure, check if focus_stopPoints affected
            for route in focus_affectedRoutes:
                impactedName = []
                for i in route:
                    if i['stopPoint']['stationNaptan'] in tflData['focus_stopPoints']:
                        impactedName.append(i['stopPoint']['commonName'].replace(' Station', '').replace(' Underground', '').replace(' DLR', ''))
                if impactedName:
                    return 1, f"{line} Key Stations impacted: {', '.join(impactedName)}"
                else:
                    return 0, f"{line} Service is Good"  
            return 0, f"{line} Service is Good"  
  
        else:
            return 0, f"{line} Service is Good"  


def tfl_healthCheck():
    url = f"https://api.tfl.gov.uk/Line/Mode/tube,dlr/Status?detail=true&app_key={tflPrimary_KEY}"
    responseTFL = requests.get(url).json()
    district = [x for x in responseTFL if x.get('id') == 'district'][0]
    dlr = [x for x in responseTFL if x.get('id') == 'dlr'][0]

    districtV = severityValidator('District', 'inbound', district.get('lineStatuses'))
    dlrV = severityValidator('DLR', 'inbound', dlr.get('lineStatuses'))

    messages, codes = [districtV[1], dlrV[1]], [districtV[0], dlrV[0]]
    return (codes, '\n'.join(messages))




















########## ---------------------------------------- M A I N ---------------------------------------- ##########
def main(label, type):
    Brief = f"{label} Aqeel,"

    if type == 'Morning':
        Brief += "\n" + weather_healthCheck()

    tflBrief = tfl_healthCheck()
    if 1 in tflBrief[0]: 
        Brief += f"\n\nTRAIN STATUS\n\n{tflBrief[1]}"
        Brief = Brief.replace(f'{label} Aqeel', f'⚠️ {label} Aqeel')
    
    if type == 'Morning':
        Brief += "\n\n" + news_Retreiver()

    if len(Brief) > 20:
        bot.send_message(449533455, Brief, parse_mode='MarkdownV2')
    return Brief





if command == 'Morning':
    main("Morning", command)

if command == "MorningDouble":
    main("Morning", command)
    
if command == "Afternoon":
    main("Afternoon", command)

if command == "Tidings":  # --- Manual Activation run as if morning
    main("Tidings", "Morning")
