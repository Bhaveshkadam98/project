import { useState } from "react";
import "./App.css";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Textarea } from "./components/ui/textarea";
import { Label } from "./components/ui/label";
import { Separator } from "./components/ui/separator";
import { Badge } from "./components/ui/badge";
import { Toaster, toast } from "sonner";
import { 
  TreePine, 
  Recycle, 
  Flame, 
  Droplets, 
  MapPin,
  Calculator,
  Leaf
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const ActivityCard = ({ icon: Icon, title, points, isSelected, onClick, color }) => (
  <Card 
    className={`cursor-pointer transition-all duration-300 hover:shadow-lg hover:scale-105 ${
      isSelected ? `ring-2 ring-${color}-500 bg-${color}-50` : 'hover:bg-gray-50'
    }`}
    onClick={onClick}
  >
    <CardContent className="p-6 text-center">
      <Icon className={`w-8 h-8 mx-auto mb-3 ${isSelected ? `text-${color}-600` : 'text-gray-600'}`} />
      <h3 className="font-semibold text-gray-800 mb-2">{title}</h3>
      <Badge variant="secondary" className="text-xs">
        +{points} points
      </Badge>
    </CardContent>
  </Card>
);

const InputSection = ({ activity, data, onChange }) => {
  const inputConfigs = {
    'tree-planting': {
      label: 'Number of Trees Planted',
      type: 'number',
      placeholder: 'Enter number of trees',
      key: 'tree_planting'
    },
    'campus-cleanup': {
      label: 'Distance Cleaned (km)',
      type: 'number',
      placeholder: 'Enter distance in kilometers',
      key: 'campus_cleanup'
    },
    'recycling': {
      label: 'Weight Recycled (kg)',
      type: 'number',
      placeholder: 'Enter weight in kg',
      key: 'recycling'
    },
    'energy-efficient': {
      label: 'Energy Efficient Actions Taken',
      type: 'textarea',
      placeholder: 'Describe the energy efficient actions you took...',
      key: 'energy_efficient'
    },
    'water-conservation': {
      label: 'Water Conservation',
      type: 'dual',
      key1: 'water_conservation_actions',
      key2: 'water_conservation_liters'
    }
  };

  const config = inputConfigs[activity];
  if (!config) return null;

  if (config.type === 'dual') {
    return (
      <div className="space-y-4">
        <div>
          <Label htmlFor="water-actions" className="text-sm font-medium text-gray-700">
            Water Conservation Actions
          </Label>
          <Textarea
            id="water-actions"
            placeholder="Describe water conservation actions taken..."
            value={data.water_conservation_actions || ''}
            onChange={(e) => onChange('water_conservation_actions', e.target.value)}
            className="mt-1"
          />
        </div>
        <div className="text-center text-sm text-gray-500 font-medium">OR</div>
        <div>
          <Label htmlFor="water-liters" className="text-sm font-medium text-gray-700">
            Water Saved (liters)
          </Label>
          <Input
            id="water-liters"
            type="number"
            placeholder="Enter liters of water saved"
            value={data.water_conservation_liters || ''}
            onChange={(e) => onChange('water_conservation_liters', e.target.value)}
            className="mt-1"
          />
        </div>
      </div>
    );
  }

  if (config.type === 'textarea') {
    return (
      <div>
        <Label htmlFor={activity} className="text-sm font-medium text-gray-700">
          {config.label}
        </Label>
        <Textarea
          id={activity}
          placeholder={config.placeholder}
          value={data[config.key] || ''}
          onChange={(e) => onChange(config.key, e.target.value)}
          className="mt-1"
        />
      </div>
    );
  }

  return (
    <div>
      <Label htmlFor={activity} className="text-sm font-medium text-gray-700">
        {config.label}
      </Label>
      <Input
        id={activity}
        type={config.type}
        placeholder={config.placeholder}
        value={data[config.key] || ''}
        onChange={(e) => onChange(config.key, e.target.value)}
        className="mt-1"
      />
    </div>
  );
};

function App() {
  const [selectedActivities, setSelectedActivities] = useState(new Set());
  const [inputData, setInputData] = useState({});
  const [isCalculating, setIsCalculating] = useState(false);
  const [result, setResult] = useState(null);

  const activities = [
    {
      id: 'tree-planting',
      title: 'Tree Planting',
      points: 50,
      icon: TreePine,
      color: 'emerald'
    },
    {
      id: 'recycling',
      title: 'Recycling',
      points: 30,
      icon: Recycle,
      color: 'blue'
    },
    {
      id: 'campus-cleanup',
      title: 'Campus Cleanup',
      points: 25,
      icon: MapPin,
      color: 'orange'
    },
    {
      id: 'energy-efficient',
      title: 'Energy Efficient Step',
      points: 35,
      icon: Flame,
      color: 'yellow'
    },
    {
      id: 'water-conservation',
      title: 'Water Conservation',
      points: 40,
      icon: Droplets,
      color: 'cyan'
    }
  ];

  const toggleActivity = (activityId) => {
    const newSelected = new Set(selectedActivities);
    if (newSelected.has(activityId)) {
      newSelected.delete(activityId);
    } else {
      newSelected.add(activityId);
    }
    setSelectedActivities(newSelected);
  };

  const handleInputChange = (key, value) => {
    setInputData(prev => ({
      ...prev,
      [key]: value
    }));
  };

  const calculateCarbon = async () => {
    if (selectedActivities.size === 0) {
      toast.error("Please select at least one activity to calculate carbon savings.");
      return;
    }

    // Validate that selected activities have input data
    const hasInputs = Array.from(selectedActivities).some(activity => {
      const config = {
        'tree-planting': 'tree_planting',
        'campus-cleanup': 'campus_cleanup',
        'recycling': 'recycling',
        'energy-efficient': 'energy_efficient',
        'water-conservation': ['water_conservation_actions', 'water_conservation_liters']
      };
      
      const keys = Array.isArray(config[activity]) ? config[activity] : [config[activity]];
      return keys.some(key => inputData[key] && inputData[key].toString().trim() !== '');
    });

    if (!hasInputs) {
      toast.error("Please provide input data for at least one selected activity.");
      return;
    }

    setIsCalculating(true);
    
    try {
      const response = await axios.post(`${API}/calculate-carbon`, inputData);
      setResult(response.data);
      toast.success("Carbon calculation completed successfully!");
    } catch (error) {
      console.error('Error calculating carbon:', error);
      toast.error("Error calculating carbon. Please try again.");
    } finally {
      setIsCalculating(false);
    }
  };

  const resetCalculator = () => {
    setSelectedActivities(new Set());
    setInputData({});
    setResult(null);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-teal-50 to-cyan-50">
      <div className="max-w-6xl mx-auto p-6">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="flex items-center justify-center mb-4">
            <div className="bg-emerald-600 p-3 rounded-full mr-3">
              <Leaf className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-4xl font-bold text-gray-800">Carbon Calculator</h1>
          </div>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Calculate your environmental impact by tracking your eco-friendly activities. 
            Every small action contributes to a healthier planet.
          </p>
        </div>

        {!result ? (
          <>
            {/* Activity Selection */}
            <Card className="mb-8 shadow-lg border-0 bg-white/80 backdrop-blur-sm">
              <CardHeader>
                <CardTitle className="text-2xl text-gray-800 flex items-center">
                  <Calculator className="w-6 h-6 mr-2 text-emerald-600" />
                  Select Your Activities
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {activities.map((activity) => (
                    <ActivityCard
                      key={activity.id}
                      icon={activity.icon}
                      title={activity.title}
                      points={activity.points}
                      color={activity.color}
                      isSelected={selectedActivities.has(activity.id)}
                      onClick={() => toggleActivity(activity.id)}
                    />
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Input Section */}
            {selectedActivities.size > 0 && (
              <Card className="mb-8 shadow-lg border-0 bg-white/80 backdrop-blur-sm">
                <CardHeader>
                  <CardTitle className="text-xl text-gray-800">Activity Details</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-6">
                    {Array.from(selectedActivities).map((activity, index) => (
                      <div key={activity}>
                        {index > 0 && <Separator className="my-6" />}
                        <div className="flex items-center mb-4">
                          <div className="w-2 h-2 bg-emerald-500 rounded-full mr-3"></div>
                          <h3 className="text-lg font-semibold text-gray-700">
                            {activities.find(a => a.id === activity)?.title}
                          </h3>
                        </div>
                        <InputSection
                          activity={activity}
                          data={inputData}
                          onChange={handleInputChange}
                        />
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Calculate Button */}
            {selectedActivities.size > 0 && (
              <div className="text-center">
                <Button
                  onClick={calculateCarbon}
                  disabled={isCalculating}
                  className="px-8 py-3 text-lg bg-emerald-600 hover:bg-emerald-700 text-white rounded-full shadow-lg hover:shadow-xl transition-all duration-300"
                >
                  {isCalculating ? "Calculating..." : "Calculate Carbon Impact"}
                </Button>
              </div>
            )}
          </>
        ) : (
          /* Results Section */
          <Card className="shadow-xl border-0 bg-white/90 backdrop-blur-sm">
            <CardHeader className="text-center">
              <CardTitle className="text-3xl text-gray-800 mb-2">
                Carbon Calculation Results
              </CardTitle>
              <div className="flex items-center justify-center">
                <div className="bg-emerald-100 px-6 py-3 rounded-full">
                  <span className="text-4xl font-bold text-emerald-700">
                    {result.total_co2_saved.toFixed(2)} kg
                  </span>
                  <span className="text-sm text-emerald-600 ml-2">CO₂ saved</span>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              <Separator />
              
              <div>
                <h3 className="text-xl font-semibold text-gray-800 mb-3">Detailed Breakdown</h3>
                <div className="bg-gray-50 p-4 rounded-lg">
                  <p className="text-gray-700 whitespace-pre-wrap">{result.detailed_breakdown}</p>
                </div>
              </div>

              <div>
                <h3 className="text-xl font-semibold text-gray-800 mb-3">Impact Summary</h3>
                <div className="bg-emerald-50 p-4 rounded-lg border-l-4 border-emerald-500">
                  <p className="text-gray-700">{result.calculation_summary}</p>
                </div>
              </div>

              <div className="flex justify-center space-x-4">
                <Button
                  onClick={resetCalculator}
                  variant="outline"
                  className="px-6 py-2 border-emerald-600 text-emerald-600 hover:bg-emerald-600 hover:text-white transition-all duration-300"
                >
                  Calculate Again
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
      
      <Toaster position="top-right" richColors />
    </div>
  );
}

export default App;