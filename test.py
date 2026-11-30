import airportsdata


iata_airports = airportsdata.load("IATA")
print(iata_airports["DAC"])

