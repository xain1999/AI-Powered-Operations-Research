"""Numbered requirements for Kestrelwood Plant 1 planning, as agreed
with the operations director after the clarifying questions."""
REQUIREMENTS = {
    "R1": "Maximize sales contribution minus holding and overtime "
          "costs over the four-week horizon.",
    "R2": "Each unit uses fixed hours of machining, assembly and "
          "finishing.",
    "R3": "Regular hours are fixed per resource and week. Machining "
          "has 120 h in week 3 because of maintenance.",
    "R4": "Overtime is allowed up to a weekly limit per resource, at "
          "a cost per hour.",
    "R5": "Sales in a week cannot exceed the demand forecast. Unmet "
          "demand is lost, not backordered.",
    "R6": "Contract deliveries for housings and couplings must be "
          "met every week.",
    "R7": "Stock carried from one week to the next costs a holding "
          "cost per unit per week.",
    "R8": "Stock at the end of each week must fit in the warehouse.",
    "R9": "Stock of each product at the end of week 4 must be at "
          "least its starting stock.",
}
