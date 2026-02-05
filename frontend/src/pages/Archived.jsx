import { useState, useEffect, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { UserContext, API } from '../App';
import { Button } from '../components/ui/button';
import { toast } from 'sonner';
import { ArrowLeft, RotateCcw, Trash2, Ghost } from 'lucide-react';
import axios from 'axios';
import { 
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, 
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger 
} from '../components/ui/alert-dialog';

const Archived = () => {
  const { user } = useContext(UserContext);
  const navigate = useNavigate();
  const [archivedPeople, setArchivedPeople] = useState([]);
  const [loading, setLoading] = useState(true);
  const [restoring, setRestoring] = useState(null);

  useEffect(() => {
    const fetchArchived = async () => {
      if (!user?.id) return;
      try {
        const res = await axios.get(`${API}/people/archived?user_id=${user.id}`);
        setArchivedPeople(res.data);
      } catch (error) {
        console.error('Failed to fetch archived:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchArchived();
  }, [user?.id]);

  const handleRestore = async (personId, name) => {
    setRestoring(personId);
    try {
      await axios.post(`${API}/people/${personId}/restore`);
      setArchivedPeople(archivedPeople.filter(p => p.id !== personId));
      toast.success(`${name} restored to your orbit!`);
    } catch (error) {
      toast.error('Failed to restore');
    } finally {
      setRestoring(null);
    }
  };

  const handlePermanentDelete = async (personId, name) => {
    try {
      await axios.delete(`${API}/people/${personId}/permanent`);
      setArchivedPeople(archivedPeople.filter(p => p.id !== personId));
      toast.success(`${name} permanently deleted`);
    } catch (error) {
      toast.error('Failed to delete');
    }
  };

  const getPlanetClass = (person) => {
    if (person.relationship_type === 'partner') return 'planet-partner';
    const archetype = (person.archetype || 'anchor').toLowerCase();
    return `planet-${archetype}`;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="stars-bg" />
        <div className="relative z-10 text-center">
          <div className="w-16 h-16 mx-auto rounded-full bg-slate-700 animate-pulse" />
          <p className="mt-4 text-slate-400">Loading archived...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen relative pb-8" data-testid="archived-page">
      {/* Stars background */}
      <div className="stars-bg" />
      
      {/* Content */}
      <div className="relative z-10">
        {/* Header */}
        <div className="p-4 flex items-center gap-3 border-b border-white/5">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => navigate('/settings')}
            className="h-10 w-10 rounded-full bg-slate-900/60 backdrop-blur-md border border-white/10 text-white"
            data-testid="archived-back-btn"
          >
            <ArrowLeft className="w-5 h-5" />
          </Button>
          <h1 className="font-heading font-bold text-xl text-white">Archived People</h1>
        </div>
        
        {/* Content */}
        <div className="p-4">
          {archivedPeople.length === 0 ? (
            <div className="text-center py-16">
              <Ghost className="w-16 h-16 mx-auto mb-4 text-slate-600" />
              <h2 className="font-heading font-bold text-xl text-white mb-2">No archived people</h2>
              <p className="text-slate-400 mb-6">People you archive will appear here. You can restore them anytime.</p>
              <Button onClick={() => navigate('/universe')} className="btn-primary">
                Back to Universe
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-sm text-slate-400 mb-4">
                {archivedPeople.length} archived {archivedPeople.length === 1 ? 'person' : 'people'}
              </p>
              
              {archivedPeople.map(person => (
                <div 
                  key={person.id}
                  className="glass-panel rounded-xl p-4 flex items-center gap-4"
                >
                  <div className={`w-12 h-12 rounded-full ${getPlanetClass(person)} opacity-50`} />
                  
                  <div className="flex-1">
                    <h3 className="font-medium text-white">{person.name}</h3>
                    <p className="text-xs text-slate-500 capitalize">
                      {person.relationship_type}
                      {person.relationship_subtype && ` • ${person.relationship_subtype}`}
                    </p>
                  </div>
                  
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleRestore(person.id, person.name)}
                      disabled={restoring === person.id}
                      className="bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20"
                      data-testid={`restore-${person.id}`}
                    >
                      <RotateCcw className={`w-4 h-4 mr-1 ${restoring === person.id ? 'animate-spin' : ''}`} />
                      Restore
                    </Button>
                    
                    <AlertDialog>
                      <AlertDialogTrigger asChild>
                        <Button
                          variant="outline"
                          size="sm"
                          className="bg-red-500/10 border-red-500/30 text-red-400 hover:bg-red-500/20"
                          data-testid={`delete-${person.id}`}
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </AlertDialogTrigger>
                      <AlertDialogContent className="glass-panel border-white/10">
                        <AlertDialogHeader>
                          <AlertDialogTitle className="text-white">Permanently delete {person.name}?</AlertDialogTitle>
                          <AlertDialogDescription className="text-slate-400">
                            This will permanently delete {person.name} and all their meteors. This cannot be undone.
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel className="btn-secondary">Cancel</AlertDialogCancel>
                          <AlertDialogAction 
                            onClick={() => handlePermanentDelete(person.id, person.name)}
                            className="bg-red-500 hover:bg-red-600 text-white"
                          >
                            Delete Forever
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Archived;
